# AudioShake CLI - Summary of Changes

## Overview
Successfully converted `audioshake.py` from a module designed for integration with a lyrics transcription framework into a standalone CLI tool that supports both transcription/alignment and stem separation tasks via the AudioShake Tasks API.

## Key Changes

### 1. Removed Dependencies
- ✅ Removed all dependencies on `lyrics_transcriber` module
- ✅ Now uses only standard library + `requests`
- ✅ Self-contained, no external custom packages required

### 2. Added CLI Interface
- ✅ Full `argparse` integration with two main commands:
  - `transcribe` - Lyrics transcription and alignment
  - `separate` - Audio stem separation
- ✅ Comprehensive help text with examples
- ✅ Support for all major options and parameters

### 3. Core Functionality

#### Transcription (`transcribe` command)
- Upload audio file to AudioShake
- Create alignment task via Tasks API
- Poll for completion with timeout handling
- Download and save JSON results
- Display transcribed text

#### Stem Separation (`separate` command)
- Upload audio file to AudioShake
- Create separation task for specified model
- Support for all separation models (vocals, instrumental, drums, bass, etc.)
- Support for model variants (high_quality, two_speaker, etc.)
- Support for multiple output formats
- Download and save separated audio files

### 4. Features Added
- ✅ Configurable output directory (`--output-dir`)
- ✅ Configurable timeout (`--timeout`)
- ✅ Verbose logging mode (`-v`)
- ✅ API token via environment variable or CLI flag
- ✅ Proper error handling with custom exceptions
- ✅ Request timeouts to prevent hanging
- ✅ Progress updates during long-running tasks
- ✅ UTF-8 encoding for text files

### 5. API Integration
- ✅ Uses AudioShake Tasks API (not legacy job API)
- ✅ Unified workflow for both transcription and separation
- ✅ Proper polling with retry logic
- ✅ Handles task status transitions
- ✅ Error detection and reporting

### 6. Files Created
- `audioshake.py` - Main CLI script (executable)
- `README.md` - Comprehensive documentation
- `requirements.txt` - Python dependencies
- `.gitignore` - Ignore patterns for output and temp files
- `CHANGES.md` - This summary document

## Usage Examples

### Transcription
```bash
# Basic transcription
python audioshake.py transcribe song.mp3

# With language specification
python audioshake.py transcribe song.mp3 --language en

# Verbose mode
python audioshake.py transcribe song.mp3 -v
```

### Stem Separation
```bash
# Separate vocals
python audioshake.py separate song.mp3 --model vocals --format wav

# High quality vocals
python audioshake.py separate song.mp3 --model vocals --format wav --variant high_quality

# Multiple formats
python audioshake.py separate song.mp3 --model instrumental --format wav --format mp3

# Drums to MP3
python audioshake.py separate track.mp3 --model drums --format mp3

# Custom output directory
python audioshake.py separate song.mp3 --model vocals --format wav --output-dir ./stems
```

## Available Models

### Separation Models
- `vocals` - Extract vocals (supports `high_quality` variant)
- `instrumental` - Extract instrumental (supports `high_quality` variant)
- `drums` - Extract drums
- `bass` - Extract bass
- `guitar` - Extract guitar
- `piano` - Extract piano
- `strings` - Extract strings
- `wind` - Extract wind instruments
- `dialogue` - Extract dialogue (film/TV)
- `music_removal` - Remove music (film/TV)
- `multi_voice` - Separate multiple voices (supports `two_speaker`, `n_speaker` variants)
- `other` - Other sounds
- `music_fx` - Music effects
- `effects` - Effects

### Output Formats
- Audio: `wav`, `mp3`, `mp4`, `aac`, `flac`, `aiff`, `pcm`
- Video: `mp4`, `mov`
- Text: `txt`, `json`

## Technical Improvements
- Request timeouts prevent hanging on network issues
- Proper exception chaining for better error traceability
- UTF-8 encoding for JSON output
- Stream downloads for large audio files
- Comprehensive logging with debug mode
- Input validation before API calls
- Graceful error handling and user-friendly messages

## Testing
✅ Script executes and displays help correctly
✅ Both subcommands (transcribe, separate) show proper help
✅ All linting warnings addressed (except harmless import detection)
✅ Ready for use with real API token

## Next Steps
1. Set your `AUDIOSHAKE_API_TOKEN` environment variable
2. Install dependencies: `pip install -r requirements.txt`
3. Test with an audio file:
   ```bash
   python audioshake.py transcribe test.mp3
   ```
4. Check output in `./output/` directory

## API Documentation References
- Tasks API: https://docs.audioshake.ai/tasks
- Stem Separation: https://docs.audioshake.ai/stem-separation
- Dashboard: https://dashboard.audioshake.ai

