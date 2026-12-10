# Rebuilding OO NOI MOTO

Layout mirrors the job folder: `make/` (sources), `out/logo/` (the hand-built SVG marks). Fonts live in `../fonts/`;
copy them to `make/fonts/` (or symlink) before rendering. The three CC0 photo bases are not committed; download the
Flickr "_k" sizes into `make/` as `base_gate_k.jpg` (photo 55606881427), `base_wall_k.jpg` (55589672059) and
`base_hoist_k.jpg` (55608017813), all by Mussi Katz, CC0. Then, with no-slop-studio at `$NSS`:

    export PATH=~/.local/bin:$PATH; unset PYTHONPATH
    bash make/build_all.sh && uv run make/write_prov.py

`make/build_logo.py` documents the construction (unit 10, lobes 5.5u on a 12u pitch, holes 2.5u, ring 3u).
