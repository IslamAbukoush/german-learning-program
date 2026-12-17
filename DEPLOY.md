# Deploy Deutsch

Import this GitHub repository into Vercel with the repository root as the project root. Leave the build command and output directory overrides off. The checked-in vercel.json runs `python3 build_vercel.py` and serves `public/`. No secrets, dependencies or database service are required.

The nine files in audio-parts are raw consecutive pieces of the original audio.sqlite database. The build joins them locally, verifies the SHA-256 digest and exports the original recordings and photographs. Vercel rewrites the same audio and media URLs used by the desktop launcher to these static files. Only the public directory is served.

On a fresh local clone, run `python build_vercel.py` once to restore the database before using the Windows launcher. For browser testing, use the desktop server or Vercel with its rewrites enabled.
