---
layout: default
title: HDR Metadata Tests
nav_order: 6.33
parent: Test Output
---

# HDR Metadata Tests

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

Which encoders and containers keep the HDR10 static metadata: the mastering display color volume and the content
light level (MaxCLL, MaxFALL). The metadata can be in two places:

* **The container**: the `mdcv` and `clli` boxes in MOV and MP4, the MasteringMetadata element in Matroska and WebM,
  or the MXF descriptor. This is what most players read.
* **The bitstream**: SEI messages in H.264 and HEVC, metadata OBUs in AV1, metadata in APV. This survives a remux to
  any container.

How to set the metadata, and what we recommend, is in
[HDR Encoding](../../enctests/HDR_Encoding.html#hdr-metadata-codecs). Whether a player uses it is a separate
question; see [HDR Display Tests](../hdr-metadata-display/hdr-display-tests.html).

## Results

{% include_relative summary.md %}

## How the tests work

The tests are in
[`enctests/test_configs/hdr_metadata_tests.yml`](https://github.com/AcademySoftwareFoundation/EncodingGuidelines/blob/main/enctests/test_configs/hdr_metadata_tests.yml).
Each encodes a one-second clip of the HDR clip chart, `sourceimages/hdr_clip_chart.png`, and checks:

* The container's values, read with `ffprobe -show_entries stream_side_data_list`.
* The bitstream's values, read with `-bsf:v trace_headers` and converted to the same units as `-mastering_display`.
* The picture, for the Y'CbCr codecs: the conversion with the BT.2020 matrix has to match the ideal one.

A known issue is a result we expect to fail; it turns into an unexpected pass when FFmpeg fixes it. HTJ2K is
encoded with `ojph_compress`, and `enctests/bin/htj2k_encodewrap.csh` wraps the codestream with `-c:v copy`, so it
needs `ojph_compress` on the `PATH`.

To rerun, from `enctests/`, once per FFmpeg version:

```console
python -m testframework.main --test-config test_configs/hdr_metadata_tests.yml --source-folder ./sources --force
```

Then, from the repository root, regenerate the tables:

```console
python3 tests/hdr_metadata_summary.py --versions 8.1 9.0.2 9.1
```

The test run also writes an HTML report, `hdr-metadata-tests.html`, next to the encoded files. It links to each
movie, so the 1000 and 4000 cd/m² versions of a file can be compared in a player.
