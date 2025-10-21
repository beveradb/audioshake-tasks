# AudioShake CLI

A command-line tool for interacting with the AudioShake API to perform lyrics transcription/alignment and audio stem separation.

## Prerequisites

- Python 3.7+
- AudioShake API token (get one from [AudioShake Dashboard](https://dashboard.audioshake.ai))

## Installation

Install required dependencies:

```bash
pip install requests
```

## Setup

Set your API token as an environment variable:

```bash
export AUDIOSHAKE_API_TOKEN="your-api-token-here"
```

Alternatively, you can pass it via the `--api-token` flag.

## Usage

### Transcription

Transcribe and align lyrics from an audio file:

```bash
python audioshake.py transcribe song.mp3
```

With language specification:

```bash
python audioshake.py transcribe song.mp3 --language en
```

### Stem Separation

Separate vocals:

```bash
python audioshake.py separate song.mp3 --model vocals --format wav
```

Separate with high quality variant:

```bash
python audioshake.py separate song.mp3 --model vocals --format wav --variant high_quality
```

Separate instrumental with multiple output formats:

```bash
python audioshake.py separate song.mp3 --model instrumental --format wav --format mp3
```

### Available Models

#### Stem Separation Models:
- `vocals` - Extract vocals
- `instrumental` - Extract instrumental
- `drums` - Extract drums
- `bass` - Extract bass
- `guitar` - Extract guitar
- `piano` - Extract piano
- `strings` - Extract strings
- `wind` - Extract wind instruments
- `dialogue` - Extract dialogue (for film/TV)
- `music_removal` - Remove music (for film/TV)
- `multi_voice` - Separate multiple voices
- `other` - Other sounds

#### Variants:
- `high_quality` - Available for vocals and instrumental
- `two_speaker` - For multi_voice
- `n_speaker` - For multi_voice

### Options

```
--output-dir DIR      Output directory for results (default: ./output)
--timeout MINUTES     Timeout in minutes (default: 20)
--api-token TOKEN     API token (or use AUDIOSHAKE_API_TOKEN env var)
--residual            Include residual audio (separation only)
-v, --verbose         Enable verbose logging
```

### Examples

```bash
# Transcribe audio with verbose output
python audioshake.py transcribe my_song.mp3 -v

# Separate drums in WAV format
python audioshake.py separate track.mp3 --model drums --format wav

# Separate vocals with high quality variant
python audioshake.py separate vocals.mp3 --model vocals --format wav --variant high_quality

# Separate multiple voices
python audioshake.py separate interview.mp3 --model multi_voice --format wav --variant two_speaker

# Custom output directory and timeout
python audioshake.py separate song.mp3 --model instrumental --format wav --output-dir ./stems --timeout 30
```

## Output

- **Transcription**: Saves JSON file with lyrics, timing, and word-level alignment to output directory
- **Separation**: Downloads separated audio files to output directory

All files are named based on the input filename with appropriate suffixes.

## Error Handling

The script includes comprehensive error handling:
- API authentication errors
- File upload failures
- Task timeouts
- Processing errors
- Network issues

Use `-v` flag for detailed error information and debugging.

## API Documentation

For more details on the AudioShake API:
- [Tasks API Documentation](https://docs.audioshake.ai/tasks)
- [Stem Separation Documentation](https://docs.audioshake.ai/stem-separation)

