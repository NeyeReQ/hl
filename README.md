# Hogwarts Legacy — Polish Voiceover

Toolkit for building a Polish fan-made dialogue voice pack for the PC version of **Hogwarts Legacy**.

The repository starts with the production pipeline, not with pre-generated dialogue audio. Game assets, original voice files, and generated voice files are intentionally kept outside GitHub; the player builds the local mod from their own installation and selected TTS provider.

## Goal

Replace spoken story dialogue with Polish speech while leaving the game UI, music, ambience, and sound effects untouched.

This is a voice replacement project. It is **not** a subtitles-only translation and it does not imitate the original actors. Character voices are assigned from independently generated Polish TTS voices.

## What is in this repository

- `data/dialogue_template.csv` — normalized manifest format for one replacement per original Wwise media ID.
- `data/voice_profiles.example.json` — example character-to-voice assignments.
- `tools/validate_manifest.py` — checks IDs, translations, voice assignments, and missing entries.
- `tools/generate_edge_tts.py` — generates Polish preview/source audio using the two Polish Microsoft Edge neural voices.
- `tools/convert_to_wav.ps1` — converts generated MP3 files to PCM WAV for Wwise Authoring.
- `tools/build_pak.ps1` — checks manifest coverage and packages only enabled Wwise `.wem` files into a Hogwarts Legacy override PAK.

## Current status

This is the initial toolchain scaffold. **There is no finished Polish voice pack in this repository yet.** A complete story dub still needs the dialogue manifest, Polish translations, generated audio, Wwise conversion, and in-game testing.

The audio replacement route is based on community-documented Hogwarts Legacy voice modding: voice media can be overridden under `Phoenix/Content/WwiseAudio/windows/en-us` inside a `~mods` PAK. The mod must be tested against the player's exact game build and original media IDs.

## Requirements

- Windows 10/11.
- Python 3.10+.
- Python package: `edge-tts` (only needed for TTS generation).
- FFmpeg available on `PATH` (only needed for MP3 → WAV conversion).
- Audiokinetic Wwise Authoring matching the game's audio format/version, for WAV → WEM conversion.
- UnrealPak compatible with the game's Unreal Engine 4.27.2 packaging format.

Do not download proprietary Wwise or Unreal Engine executables from unofficial repacks. Install them from their official sources and respect their licences.

## Quick start

### 1. Install the Python dependency

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

### 2. Prepare a manifest

Copy `data/dialogue_template.csv` to `work/dialogue.csv`, then fill one row for every original voice media ID you intend to replace:

- `wem_id`: exact numeric Wwise media ID (without `.wem`).
- `character`: speaker label used by this project.
- `source_text`: source dialogue text for review.
- `polish_text`: final Polish line to speak.
- `voice`: TTS voice short name, for example `pl-PL-MarekNeural` or `pl-PL-ZofiaNeural`.
- `enabled`: `true` or `false`.

Do not guess media IDs. They must match the installed game's original Wwise media filenames. Keep separate rows for different player voice variants when the game uses different media IDs.

### 3. Validate the manifest

```powershell
py tools/validate_manifest.py --manifest work/dialogue.csv
```

### 4. Generate Polish TTS audio

```powershell
py tools/generate_edge_tts.py --manifest work/dialogue.csv --output work/tts_mp3
```

The generator supports resuming: existing MP3 files are skipped unless `--overwrite` is used. It writes one MP3 per `wem_id`.

### 5. Convert previews to WAV

```powershell
.\tools\convert_to_wav.ps1 -InputDir work/tts_mp3 -OutputDir work/wav
```

Review these files before Wwise import. TTS output is not final game audio; check pronunciation, names, emotion, pauses, and timing.

### 6. Convert WAV to WEM in Wwise

Create or use a Wwise project configured for the Hogwarts Legacy game version. Import the reviewed WAVs, configure the voice/audio settings to match the original voice media, then convert/export them as WEM. Keep the original media ID as the output filename (for example `123456789.wem`).

The Wwise project and exact conversion settings still need to be verified against the installed game build. Do not rename files based on guesses.

### 7. Build the PAK

```powershell
.\tools\build_pak.ps1 -Manifest work/dialogue.csv -WemDir work/wem -UnrealPak "C:\Path\To\UnrealPak.exe" -Output "dist\PolishVoiceover_P.pak"
```

Install the generated PAK into:

```
Hogwarts Legacy\Phoenix\Content\Paks\~mods\
```

Back up saves and test with a small handful of lines before building a large batch. Remove the PAK to roll back.

## Known limitations

- The current free Edge TTS backend exposes only a small set of Polish voices. It is useful for a first proof of concept, but may not provide enough distinct character voices for a high-quality final dub.
- A generated line can be longer or shorter than the English original. The pipeline does not yet perform automatic lip-sync or timing correction.
- Pre-rendered/cinematic video audio, non-Wwise dialogue, subtitles, and unlisted media may need separate handling.
- The coverage target is **main-story spoken dialogue first**. Side quests, ambient barks, combat reactions, player variants, and every optional line must be inventoried and tracked before claiming full-game coverage.
- No original game audio, game assets, extracted files, copyrighted scripts, or model weights belong in this repository.

## References

- [Hogwarts Legacy voice modding tutorial (Wwise/WEM/PAK workflow)](https://www.nexusmods.com/hogwartslegacy/mods/1333)
- [Hogwarts Legacy Wem Searcher and Renamer](https://www.nexusmods.com/hogwartslegacy/mods/802)
- [Hogwarts Legacy modding wiki](https://modding.wiki/en/hogwartslegacy)
- [Microsoft Edge TTS voice list](https://github.com/rany2/edge-tts)

## Project principle

Prefer correct dialogue coverage and clean installation over a misleading claim of “100% dubbed”. Every row must be traceable from its source text to its original Wwise media ID and its tested replacement audio.


### Important: the WwiseAudio folder is not in the installed game directory

Do **not** look for `Phoenix/Content/WwiseAudio/windows/en-us` as a normal folder under the game installation. In Hogwarts Legacy, the original audio assets are packed into the game's archives (for example `Phoenix/Content/Paks/pakchunk*.pak` and, on newer packaging, related container files). Use an HL-compatible FModel build to browse/extract the original assets.

The path `Phoenix/Content/WwiseAudio/windows/en-us` is the **virtual mount path inside the mod package**. Create it yourself in a staging folder, then place the replacement `.wem` files there before packaging. Example staging tree:

```text
work/mod_stage/
└── Phoenix/
    └── Content/
        └── WwiseAudio/
            └── windows/
                └── en-us/
                    └── 123456789.wem
```

The `Hogwarts Legacy Audio Files - Voiceover.csv` spreadsheet is a separate community reference database, not a file expected to exist in the game installation.
