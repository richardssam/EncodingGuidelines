#!/usr/bin/env python3


import os
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from functools import partial
import subprocess

# This allows you to do the encoding of a j2h file in a different app, and then wrap the result into a movie file with ffmpeg.
#
# Usage: htj2k_encodewrap.csh <encoder> [wrapper options] -i <source> [encoder options] <outfile>
#
# Wrapper options, passed to the ffmpeg command that wraps the codestreams (-c:v copy):
#   -r                                  frame rate (default 25)
#   -mastering_display, -content_light  HDR metadata (FFmpeg 9.0+), given before -i
#   -color_range, -colorspace, -color_primaries, -color_trc
#                                       the stream's colour tags (default 1, 1, 1, 2: limited, BT.709, BT.709,
#                                       unspecified, which the older HTJ2K configs assume)
#
# Inputs the encoder cannot read (ojph_compress takes pgm, ppm, pfm, tif or raw yuv) are first converted to a 16-bit
# PPM with ffmpeg.

ENCODER_SUFFIXES = {'.pgm', '.ppm', '.pfm', '.tif', '.tiff', '.raw', '.yuv'}


def readable_input(tmpoutputdir, file_path):
    """The source as a file the encoder can read: the source itself, or a 16-bit PPM converted from it."""
    if Path(file_path).suffix.lower() in ENCODER_SUFFIXES:
        return file_path
    ppm_path = str(Path(os.path.join(tmpoutputdir, os.path.basename(file_path))).with_suffix('.ppm'))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', file_path, '-frames:v', '1', '-pix_fmt', 'rgb48be', ppm_path]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    return ppm_path


def process_file(args, tmpoutputdir, file_path):
    input_path = Path(file_path)
    output_path = Path(os.path.join(tmpoutputdir, os.path.basename(str(input_path)))).with_suffix('.j2c')
    if os.path.exists(str(output_path)):
        print("Removing file:", output_path)
        os.remove(str(output_path))
    try:
        cmd = [f.replace("--reversible", "-reversible") for f in args[:]]
        cmd.extend(['-i', readable_input(tmpoutputdir, file_path), "-o", str(output_path)])
        print("Running:", " ".join(cmd))
        subprocess.run(cmd)
        return True, input_path, output_path
    except Exception as e:
        print("ERROR:", e)
        return False, input_path, str(e)

def main():
    # No abbreviations, so encoder options such as -colour_trans are not taken for wrapper options.
    parser = argparse.ArgumentParser(allow_abbrev=False)

    parser.add_argument(
        '-i', '--input',
        dest="input",
        action='store',
        default=[""],
        help='Provide an input file.'
    )
    parser.add_argument(
        '-start_number',
        dest="start_frame",
        default="0",
        help='Start frame for input file.'
    )
    parser.add_argument(
        '-r',
        dest="framerate",
        default="25",
        help='Frame rate'
    )
    parser.add_argument('-mastering_display', help='HDR mastering display, as for ffmpeg (9.0+).')
    parser.add_argument('-content_light', help='HDR content light level "MaxCLL,MaxFALL", as for ffmpeg (9.0+).')
    parser.add_argument('-color_range', default='1')
    parser.add_argument('-colorspace', default='1')
    parser.add_argument('-color_primaries', default='1')
    parser.add_argument('-color_trc', default='2')

    args, otherargs = parser.parse_known_args()
    outputfile = otherargs[-1]
    otherargs = otherargs[:-1] #Strip of the last argument.

    # Need to look for arguments ending in "=" so we know to merge with next arg.
    # so ["Qfactor=", "40", "Clevels=", "5"] would become ['Qfactor=40', 'Clevels=5']
    newotherargs = []
    while otherargs:
        print("OTHERARGS:", otherargs)
        arg = otherargs.pop(0)
        if arg.endswith("="):
            nextarg = otherargs.pop(0)
            arg = arg[:-1] + "=" + nextarg
        newotherargs.append(arg)
    otherargs = newotherargs

    # Configure number of workers
    max_workers = 4

    outputdir = os.path.dirname(outputfile)
    tmpoutputdir = os.path.join(outputdir, "tmpj2kfiles", os.path.basename(outputfile))
    if not os.path.exists(tmpoutputdir):
        os.makedirs(tmpoutputdir)

    # Get list of files
    inputfile = args.input
    print("Processing input file spec:", inputfile)
    files = []
    if "%" in inputfile:
        startframe = int(args.start_frame)
        infile = inputfile % startframe
        while os.path.exists(infile):
            files.append(infile)
            startframe = startframe + 1
            infile = inputfile % startframe
            print("Checking:", infile)
    else:
        files.append(inputfile)
    # files = list(Path('directory').glob('*.txt'))

    # Process files with progress bar
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(partial(process_file, otherargs, str(tmpoutputdir)), files))

    # Report results
    successes = [r for r in results if r[0]]
    failures = [r for r in results if not r[0]]

    print(f"\nProcessed {len(successes)} files successfully")
    if failures:
        print(f"Failed to process {len(failures)} files:")
        for _, input_path, error in failures:
            print(f"  {input_path}: {error}")
    else:
        intputfilej2k = str(Path(os.path.join(tmpoutputdir, os.path.basename(inputfile))).with_suffix('.j2c'))
        hdr_args = []
        if args.mastering_display:
            hdr_args += ['-mastering_display', args.mastering_display]
        if args.content_light:
            hdr_args += ['-content_light', args.content_light]
        cmd = ['ffmpeg'] + hdr_args + ['-f', 'image2', '-r', args.framerate,
                '-start_number', args.start_frame, '-i', intputfilej2k, '-vcodec', 'copy',
                '-color_range', args.color_range, '-colorspace', args.colorspace,
                '-color_primaries', args.color_primaries,
                '-color_trc', args.color_trc, '-y', outputfile]
        print("Running:", " ".join(cmd))
        subprocess.run(cmd)
        # Now we remove the intermediate files.




if __name__ == '__main__':
    main()
