#!/usr/bin/env python3
"""
AudioShake CLI - A command-line tool for AudioShake API operations.

Supports:
- Lyrics transcription and alignment
- Audio stem separation

Usage:
    python audioshake.py transcribe <audio_file> [options]
    python audioshake.py separate <audio_file> --model <model_name> [options]
"""

from dataclasses import dataclass
import requests
import time
import os
import sys
import argparse
import logging
from typing import Dict, Optional, Any, List
from pathlib import Path
import json


class AudioShakeError(Exception):
    """Base exception for AudioShake operations."""


@dataclass
class AudioShakeConfig:
    """Configuration for AudioShake API service."""

    api_token: Optional[str] = None
    base_url: str = "https://api.audioshake.ai"
    timeout_minutes: int = 20
    output_dir: str = "./output"


class AudioShakeAPI:
    """Handles direct API interactions with AudioShake."""

    def __init__(self, config: AudioShakeConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger

    def _validate_config(self) -> None:
        """Validate API configuration."""
        if not self.config.api_token:
            raise AudioShakeError("AudioShake API token must be provided via AUDIOSHAKE_API_TOKEN environment variable or --api-token flag")

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests."""
        self._validate_config()
        return {"x-api-key": self.config.api_token, "Content-Type": "application/json"}

    def upload_file(self, filepath: str) -> str:
        """Upload audio file and return file URL."""
        self.logger.info(f"Uploading {filepath} to AudioShake...")
        self._validate_config()

        url = f"{self.config.base_url}/upload/"
        with open(filepath, "rb") as file:
            files = {"file": (os.path.basename(filepath), file)}
            response = requests.post(url, headers={"x-api-key": self.config.api_token}, files=files, timeout=300)

        self.logger.debug(f"Upload response: {response.status_code} - {response.text}")
        response.raise_for_status()
        file_url = response.json()["link"]
        self.logger.info(f"Upload complete: {file_url}")
        return file_url

    def create_task(self, file_url: str, targets: List[Dict[str, Any]]) -> str:
        """Create task with specified targets and return task ID."""
        self.logger.info(f"Creating task for {file_url} with {len(targets)} target(s)...")

        url = f"{self.config.base_url}/tasks"
        data = {
            "url": file_url,
            "targets": targets,
        }
        
        self.logger.debug(f"Task request: {json.dumps(data, indent=2)}")
        response = requests.post(url, headers=self._get_headers(), json=data, timeout=60)
        response.raise_for_status()
        task_id = response.json()["id"]
        self.logger.info(f"Task created: {task_id}")
        return task_id

    def wait_for_task_result(self, task_id: str) -> Dict[str, Any]:
        """Poll for task completion and return results."""
        self.logger.info(f"Waiting for task {task_id} to complete...")

        url = f"{self.config.base_url}/tasks"
        start_time = time.time()
        last_status_log = start_time
        timeout_seconds = self.config.timeout_minutes * 60
        
        initial_retry_count = 0
        max_initial_retries = 5
        initial_retry_delay = 2

        while True:
            current_time = time.time()
            elapsed_time = current_time - start_time

            if elapsed_time > timeout_seconds:
                raise AudioShakeError(f"Task timed out after {self.config.timeout_minutes} minutes")

            if current_time - last_status_log >= 60:
                self.logger.info(f"Still waiting... Elapsed time: {int(elapsed_time/60)} minutes")
                last_status_log = current_time

            try:
                response = requests.get(url, headers=self._get_headers(), timeout=60)
                response.raise_for_status()
                tasks_list = response.json()
                
                task_data = None
                for task in tasks_list:
                    if task.get("id") == task_id:
                        task_data = task
                        break
                
                if not task_data:
                    if initial_retry_count < max_initial_retries:
                        initial_retry_count += 1
                        self.logger.debug(f"Task not found in list yet (attempt {initial_retry_count}/{max_initial_retries})")
                        time.sleep(initial_retry_delay)
                        continue
                    else:
                        raise AudioShakeError(f"Task {task_id} not found after {max_initial_retries} retries")
                
                targets = task_data.get("targets", [])
                if not targets:
                    raise AudioShakeError("No targets found in task response")
                
                all_completed = True
                for target in targets:
                    target_status = target.get("status")
                    target_model = target.get("model")
                    
                    if target_status == "failed":
                        error_msg = target.get("error", "Unknown error")
                        raise AudioShakeError(f"Target {target_model} failed: {error_msg}")
                    elif target_status != "completed":
                        all_completed = False
                        self.logger.debug(f"Target {target_model}: {target_status}")
                
                if all_completed:
                    self.logger.info("✓ All targets completed successfully")
                    return task_data

                initial_retry_count = 0
                
            except requests.exceptions.HTTPError as e:
                self.logger.error(f"HTTP error: {e}")
                raise AudioShakeError(f"API request failed: {e}") from e

            time.sleep(30)

    def download_output(self, output_url: str, output_path: str) -> None:
        """Download output file from URL to local path."""
        self.logger.info(f"Downloading output to {output_path}...")
        response = requests.get(output_url, stream=True, timeout=300)
        response.raise_for_status()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        self.logger.info(f"✓ Downloaded: {output_path}")


class AudioShakeCLI:
    """Command-line interface for AudioShake operations."""

    def __init__(self, config: AudioShakeConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.api = AudioShakeAPI(config, logger)

    def transcribe(self, audio_filepath: str, language: str = "en") -> None:
        """Perform transcription and alignment on audio file."""
        self.logger.info(f"Starting transcription for {audio_filepath}")
        
        # Upload file
        file_url = self.api.upload_file(audio_filepath)
        
        # Create task with alignment target
        targets = [{
            "model": "alignment",
            "formats": ["json"],
            "language": language
        }]
        
        task_id = self.api.create_task(file_url, targets)
        
        # Wait for completion
        task_data = self.api.wait_for_task_result(task_id)
        
        # Extract and save results
        self._save_transcription_results(task_data, audio_filepath)

    def _save_transcription_results(self, task_data: Dict[str, Any], original_filepath: str) -> None:
        """Save transcription results to output directory."""
        alignment_target = None
        for target in task_data.get("targets", []):
            if target.get("model") == "alignment":
                alignment_target = target
                break
        
        if not alignment_target:
            raise AudioShakeError("Alignment output not found in task results")
        
        output = alignment_target.get("output", [])
        if not output:
            raise AudioShakeError("No output found in alignment target")
        
        output_url = output[0].get("link")
        if not output_url:
            raise AudioShakeError("Output link not found")

        # Download transcription JSON
        response = requests.get(output_url, timeout=60)
        response.raise_for_status()
        transcription_data = response.json()
        
        # Save to file
        base_name = Path(original_filepath).stem
        output_path = os.path.join(self.config.output_dir, f"{base_name}_transcription.json")
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(transcription_data, f, indent=2)
        
        self.logger.info(f"✓ Transcription saved to: {output_path}")
        
        # Print summary
        text = transcription_data.get("text", "")
        self.logger.info(f"\nTranscribed text:\n{text}\n")

    def separate(self, audio_filepath: str, model: str, formats: List[str], 
                 variant: Optional[str] = None, residual: bool = False) -> None:
        """Perform stem separation on audio file."""
        self.logger.info(f"Starting stem separation for {audio_filepath}")
        self.logger.info(f"Model: {model}, Formats: {formats}")
        
        # Upload file
        file_url = self.api.upload_file(audio_filepath)
        
        # Create task with separation target
        target = {
            "model": model,
            "formats": formats,
            "residual": residual
        }
        
        if variant:
            target["variant"] = variant
        
        targets = [target]
        task_id = self.api.create_task(file_url, targets)
        
        # Wait for completion
        task_data = self.api.wait_for_task_result(task_id)
        
        # Download results
        self._save_separation_results(task_data, audio_filepath, model)

    def _save_separation_results(self, task_data: Dict[str, Any], 
                                 original_filepath: str, model: str) -> None:
        """Download and save separation results."""
        target_data = None
        for target in task_data.get("targets", []):
            if target.get("model") == model:
                target_data = target
                break
        
        if not target_data:
            raise AudioShakeError(f"Target {model} not found in task results")
        
        outputs = target_data.get("output", [])
        if not outputs:
            raise AudioShakeError(f"No output found for {model}")
        
        base_name = Path(original_filepath).stem
        
        for output_item in outputs:
            output_url = output_item.get("link")
            output_name = output_item.get("name")
            output_format = output_item.get("format")
            
            if not output_url:
                self.logger.warning(f"Skipping output with no link: {output_item}")
                continue
            
            filename = f"{base_name}_{output_name}.{output_format}"
            output_path = os.path.join(self.config.output_dir, filename)
            
            self.api.download_output(output_url, output_path)
        
        self.logger.info(f"✓ All outputs saved to: {self.config.output_dir}")


def setup_logger(verbose: bool = False) -> logging.Logger:
    """Configure and return logger."""
    logger = logging.getLogger("audioshake")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    return logger


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AudioShake CLI - Transcription and Stem Separation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Transcribe audio
  python audioshake.py transcribe song.mp3
  
  # Separate vocals
  python audioshake.py separate song.mp3 --model vocals --format wav
  
  # Separate with high quality variant
  python audioshake.py separate song.mp3 --model vocals --format wav --variant high_quality
  
  # Multiple formats
  python audioshake.py separate song.mp3 --model instrumental --format wav --format mp3

Available separation models:
  instrumental, drums, vocals, bass, other, guitar, piano, wind, strings,
  dialogue, music_removal, music_fx, effects, multi_voice
        """
    )
    
    parser.add_argument(
        "--api-token",
        help="AudioShake API token (or set AUDIOSHAKE_API_TOKEN env var)"
    )
    parser.add_argument(
        "--output-dir",
        default="./output",
        help="Output directory for results (default: ./output)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="Timeout in minutes (default: 20)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Transcribe command
    transcribe_parser = subparsers.add_parser(
        "transcribe",
        help="Transcribe and align lyrics"
    )
    transcribe_parser.add_argument(
        "audio_file",
        help="Path to audio file"
    )
    transcribe_parser.add_argument(
        "--language",
        default="en",
        help="Language code (default: en)"
    )
    
    # Separate command
    separate_parser = subparsers.add_parser(
        "separate",
        help="Perform stem separation"
    )
    separate_parser.add_argument(
        "audio_file",
        help="Path to audio file"
    )
    separate_parser.add_argument(
        "--model",
        required=True,
        help="Separation model (e.g., vocals, instrumental, drums)"
    )
    separate_parser.add_argument(
        "--format",
        dest="formats",
        action="append",
        required=True,
        help="Output format (can specify multiple times)"
    )
    separate_parser.add_argument(
        "--variant",
        help="Model variant (e.g., high_quality for vocals/instrumental)"
    )
    separate_parser.add_argument(
        "--residual",
        action="store_true",
        help="Include residual audio if supported"
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Setup logger
    logger = setup_logger(args.verbose)
    
    # Get API token
    api_token = args.api_token or os.getenv("AUDIOSHAKE_API_TOKEN")
    if not api_token:
        logger.error("Error: API token required. Set AUDIOSHAKE_API_TOKEN environment variable or use --api-token")
        sys.exit(1)
    
    # Setup config
    config = AudioShakeConfig(
        api_token=api_token,
        timeout_minutes=args.timeout,
        output_dir=args.output_dir
    )
    
    # Create CLI instance
    cli = AudioShakeCLI(config, logger)
    
    try:
        if args.command == "transcribe":
            if not os.path.exists(args.audio_file):
                logger.error(f"Error: Audio file not found: {args.audio_file}")
                sys.exit(1)
            
            cli.transcribe(args.audio_file, args.language)
            
        elif args.command == "separate":
            if not os.path.exists(args.audio_file):
                logger.error(f"Error: Audio file not found: {args.audio_file}")
                sys.exit(1)
            
            cli.separate(
                args.audio_file,
                args.model,
                args.formats,
                args.variant,
                args.residual
            )
        
        logger.info("\n✓ Done!")
        
    except AudioShakeError as e:
        logger.error(f"\n✗ Error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n✗ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
