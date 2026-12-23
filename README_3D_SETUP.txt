LITTLE WONDER WORLD - 3D VIDEO UPDATE

FILES
- kids_daily.py: updated episode builder; now uses Blender for every scene.
- lww_blender_renderer.py: procedural 3D character/environment renderer. Keep beside kids_daily.py.

IMPORTANT
This version creates actual 3D geometry in Blender. It does not turn the 2D PNG character sheet into rigged 3D models. Milo, Bibi, and Toto are recreated as stylized 3D characters in the renderer. The character sheet is no longer used to draw the video characters.

REQUIREMENTS
1. Install Blender 3.6 or newer on a Windows/macOS/Linux computer.
2. Install FFmpeg and make sure both `ffmpeg` and `ffprobe` are on PATH.
3. Install the Python packages from your existing requirements.txt (including numpy, Pillow, scipy, and edge-tts).
4. Put kids_daily.py and lww_blender_renderer.py in the same project folder.
5. Keep your existing project files, episode data, credentials, and requirements.txt.

RUN
python kids_daily.py make

Check the generated video in the out folder before uploading. Only after checking it, run:
python kids_daily.py upload

If Blender is not on PATH, set BLENDER_BIN to the full Blender executable path.
Windows PowerShell example:
$env:BLENDER_BIN = "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe"

This renderer has not been executed in this environment because Blender is not installed here. It was syntax-checked with Python, but you should make a short test render before using automatic uploads.
