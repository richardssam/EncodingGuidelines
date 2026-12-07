<!-- Made by tests/hdr_metadata_summary.py on 2026-12-07 from enctests/test_configs/hdr_metadata_tests.yml; do not edit by hand. -->

### `-mastering_display` and `-content_light`

Each row is a pair of encodes, one with a 1000 cd/m² mastering display and MaxCLL, one with 4000; "yes" means both kept the exact values. The options need FFmpeg 9.0, so earlier versions skip these tests.

| Encoder | Container | In the container | In the bitstream | FFmpeg 8.1 | FFmpeg 9.0.2 | FFmpeg 9.1 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `dnxhd` (DNxHR) | MOV | yes | not checked | skipped | ✅ | ✅ |
| `dnxhd` (DNxHR) | MXF | mastering display only, **no content light level** | not checked | skipped | ⚠️ known issue | ⚠️ known issue |
| `ffv1` | MKV | yes | not checked | skipped | ✅ | ✅ |
| `hevc_videotoolbox` | MOV | yes | **no** | skipped | ⚠️ known issue | ⚠️ known issue |
| `libaom-av1` | MP4 | yes | **no** | skipped | ⚠️ known issue | ⚠️ known issue |
| `libaom-av1` | WebM | yes | not checked | skipped | ✅ | ✅ |
| `liboapv` | MP4 | yes | yes | skipped | ✅ | ✅ |
| `libsvtav1` | MKV | yes | yes | skipped | ✅ | ✅ |
| `libsvtav1` | MP4 | yes | yes | skipped | ✅ | ✅ |
| `libsvtav1` | WebM | yes | not checked | skipped | ✅ | ✅ |
| `libvpx-vp9` | MP4 | yes | not checked | skipped | ✅ | ✅ |
| `libvpx-vp9` | WebM | yes | not checked | skipped | ✅ | ✅ |
| `libx264` | MP4 | yes | yes | skipped | ✅ | ✅ |
| `libx265` | MKV | yes | yes | skipped | ✅ | ✅ |
| `libx265` | MOV | yes | yes | skipped | ✅ | ✅ |
| `libx265` | MP4 | yes | yes | skipped | ✅ | ✅ |
| `prores_ks` | MOV | yes | not checked | skipped | ✅ | ✅ |
| `prores_videotoolbox` | MOV | yes | not checked | skipped | ✅ | ✅ |
| HTJ2K (`ojph_compress`, `-c:v copy`) | MOV | yes | not checked | skipped | ✅ | ✅ |
| HTJ2K (`ojph_compress`, `-c:v copy`) | MP4 | yes | not checked | skipped | ✅ | ✅ |
| HTJ2K (`ojph_compress`, `-c:v copy`) | MXF | mastering display only, **no content light level** | not checked | skipped | ⚠️ known issue | ⚠️ known issue |

"Not checked": the bitstream is not read for ProRes, DNxHR, FFV1 and HTJ2K (`trace_headers` cannot read them), VP9 has no place for the metadata in its bitstream, and the WebM tests check only the container.

### The encoders' own parameters

`-x265-params`, `-x264-params` and `-svtav1-params`, with no `-mastering_display` (1000 cd/m²). These work on every version, but only reach the bitstream.

| Encoder | Container | In the container | In the bitstream | FFmpeg 8.1 | FFmpeg 9.0.2 | FFmpeg 9.1 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `libx265` | MP4 | **no** | yes | ⚠️ known issue | ⚠️ known issue | ⚠️ known issue |
| `libx264` | MP4 | **no** | yes | ⚠️ known issue | ⚠️ known issue | ⚠️ known issue |
| `libsvtav1` | MP4 | **no** | yes | ⚠️ known issue | ⚠️ known issue | ⚠️ known issue |

### Both at once, with different values

`-mastering_display` says 1000 cd/m² and the encoder's own parameter 4000. The test passes when `-mastering_display` sets the container and the encoder's parameter the bitstream, so the two disagree.

| Encoder | Container | Container holds | Bitstream holds | FFmpeg 8.1 | FFmpeg 9.0.2 | FFmpeg 9.1 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `libx265` | MP4 | 1000 cd/m², MaxCLL 1000 | 4000 cd/m², MaxCLL 4000 | skipped | ✅ | ✅ |
| `libx264` | MP4 | 1000 cd/m², MaxCLL 1000 | 4000 cd/m², MaxCLL 4000 | skipped | ✅ | ✅ |
| `libsvtav1` | MP4 | 1000 cd/m², MaxCLL 1000 | 4000 cd/m², MaxCLL 4000 | skipped | ✅ | ✅ |
