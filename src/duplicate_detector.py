"""Duplicate file detection using hash comparison."""

import hashlib
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict


def compute_file_hash(file_path: Path, chunk_size: int = 8192) -> str:
    """Compute SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                sha256.update(chunk)
        return sha256.hexdigest()
    except (IOError, OSError):
        return ""


def find_duplicates(file_paths: List[Path]) -> Dict[str, List[Path]]:
    """
    Find duplicate files by comparing their hashes.

    Returns a dict mapping hash -> list of files with that hash.
    Only includes hashes that have more than one file (actual duplicates).
    """
    hash_to_files: Dict[str, List[Path]] = defaultdict(list)

    for file_path in file_paths:
        file_hash = compute_file_hash(file_path)
        if file_hash:  # Skip files that couldn't be read
            hash_to_files[file_hash].append(file_path)

    # Filter to only include duplicates (more than one file with same hash)
    duplicates = {
        hash_val: files
        for hash_val, files in hash_to_files.items()
        if len(files) > 1
    }

    return duplicates


def get_duplicate_groups(file_paths: List[Path]) -> List[List[Path]]:
    """
    Get groups of duplicate files.

    Returns a list of groups, where each group contains files with identical content.
    """
    duplicates = find_duplicates(file_paths)
    return list(duplicates.values())


def get_duplicate_set(file_paths: List[Path]) -> Set[Path]:
    """
    Get a set of all files that have duplicates.
    """
    duplicates = find_duplicates(file_paths)
    duplicate_files: Set[Path] = set()
    for files in duplicates.values():
        duplicate_files.update(files)
    return duplicate_files


def get_files_to_keep(duplicate_groups: List[List[Path]]) -> tuple[Set[Path], Set[Path]]:
    """
    Determine which files to keep and which are duplicates.

    For each group, keeps the first file (by name) and marks others as duplicates.

    Returns (files_to_keep, duplicate_files)
    """
    files_to_keep: Set[Path] = set()
    duplicate_files: Set[Path] = set()

    for group in duplicate_groups:
        # Sort by name and keep the first one
        sorted_group = sorted(group, key=lambda p: p.name.lower())
        files_to_keep.add(sorted_group[0])
        duplicate_files.update(sorted_group[1:])

    return files_to_keep, duplicate_files
