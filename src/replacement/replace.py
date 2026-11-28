import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from typing import cast

from data_collection.globals import compiled_patterns, config, file_list, skill_tag_ids, target_dir
from models.json_structure import FileListKey, JSONType, ReplaceRule
from replacement.statuses import add_status_regex
from utils.files import collect_files
from utils.parsing import split_sentences


def _get_file_type_from_filename(filename: str) -> FileListKey | None:
    """Determine file type from filename or via file_list
    
    Args:
        filename: Filename (e.g., "skill_en.json")
    
    Returns:
        File type (skill, keyword, etc.) or None if type is unknown
    """
    name_without_ext = filename.rsplit(".json", 1)[0] if ".json" in filename else filename

    for file_type in [
        "skill", "passive", "buf", "buffAbilities", "keyword", "egoGifts", "skillTag"
    ]:
        if name_without_ext in file_list.get(file_type, []):
            return cast(FileListKey, file_type)

    for file_type in [
        "skill", "passive", "buf", "buffAbilities", "keyword", "egoGifts", "skillTag"
    ]:
        if name_without_ext.startswith(file_type + "_"):
            return cast(FileListKey, file_type)
    return None


def process_replaces(status_files: list[str]):
    replace_config = config["replace"]

    if config["statuses"]["enabled"]:
        add_status_regex(replace_config, status_files)

    files = _get_replacement_files()
    file_count = len(files)
    processed_count = 0

    _pattern_compilation(replace_config)

    for filename in files:
        path = target_dir / filename
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)

            current_file_type = _get_file_type_from_filename(filename)

            active_replaces = [
                r for r in replace_config if filename not in r.get("ignoredFiles", [])
            ]
            modified_data = recursive_replace(data, active_replaces, current_file_type)

            with open(path, "w", encoding="utf-8-sig") as f:
                json.dump(modified_data, f, indent=4, ensure_ascii=False)

            print(f"{filename} processed ({processed_count + 1}/{file_count})")

        except FileNotFoundError:
            print(f"{filename} not found ({processed_count + 1}/{file_count})")
        except Exception as e:
            print(f"Error in file {filename}: {e!s}")
        finally:
            processed_count += 1


def _get_replacement_files():
    if config["limitedDirectories"]:
        return collect_files(
            file_list, "skill", "passive", "buf", "buffAbilities", "keyword", "egoGifts", "skillTag"
        )
    else:
        return list(filter(lambda x: x.endswith(".json"), os.listdir(target_dir)))


def _pattern_compilation(replace_config: list[ReplaceRule]):
    """Compile regex patterns for performance boost"""
    regex_changes = [
        change for replace in replace_config for change in replace.get("changes", [])
        if change.get("regex")
    ]
    for change in regex_changes:
        pattern = change["from"]
        if pattern not in compiled_patterns:
            compiled_patterns[pattern] = re.compile(pattern)


def recursive_replace(
    data: JSONType, replace_list: list[ReplaceRule], current_file_type: FileListKey | None = None
):
    """Recursively apply replacements to JSON fields
    
    Args:
        data: JSON data to process
        replace_list: List of active replacement rules
        current_file_type: Current file type (skill, keyword, etc.) or None if unknown
    
    Returns:
        Processed JSON data
    """
    if isinstance(data, dict):
        for key in data:
            for replace_config in replace_list:
                if key in replace_config["fields"] and isinstance(data[key], str):
                    data[key] = replace_in_string(data[key], replace_config, current_file_type)
            data[key] = recursive_replace(data[key], replace_list, current_file_type)
    elif isinstance(data, list):

        def process_item(item: JSONType) -> JSONType:
            return recursive_replace(item, replace_list, current_file_type)

        data = list(ThreadPoolExecutor().map(process_item, data))

    return data


def replace_in_string(
    data: str, replace_config: ReplaceRule, current_file_type: FileListKey | None = None
):
    """Apply replacements via regex or plain text
    
    Args:
        data: String to process
        replace_config: Replacement configuration
        current_file_type: Current file type (skill, keyword, etc.) or None if unknown
    
    Returns:
        Processed string
    """
    skill_tag_persistence: bool = config["skillTagPersistence"]
    sentences = split_sentences(data)
    processed_sentences: list[str] = []
    skill_tag_regex = re.compile(r"^(?:<[^>]+>\s*)*((?:\[(?:" + "|".join(skill_tag_ids) + r")])+)")

    for sentence in sentences:
        skill_tag_match = skill_tag_regex.match(sentence) if skill_tag_persistence else None

        for change in replace_config.get("changes", []):
            # Check ignoredFiles for current replacement
            ignored_files = change.get("ignoredFiles", [])

            # Skip replacement if file type is in ignored list
            if ignored_files and current_file_type and current_file_type in ignored_files:
                continue

            from_pattern = change["from"]
            to_pattern = change.get("to", "")
            use_regex = change.get("regex", False)

            if use_regex:
                pattern = compiled_patterns[from_pattern]
                if not pattern:
                    raise Exception("Pattern not compiled")
                try:
                    if skill_tag_match:
                        first_part = sentence[:skill_tag_match.end()]
                        rest_of_sentence = sentence[skill_tag_match.end():]
                        rest_of_sentence = pattern.sub(to_pattern, rest_of_sentence)
                        sentence = f"{first_part}{rest_of_sentence}" if rest_of_sentence else first_part
                    else:
                        sentence = pattern.sub(to_pattern, sentence)
                except Exception as e:
                    print(
                        f"Failed to apply <{from_pattern}> to <{sentence}>: {e}\n"
                        f"pattern: {pattern}\n"
                        f"to: {to_pattern}\n"
                    )
            else:
                sentence = sentence.replace(from_pattern, cast(str, to_pattern))

        processed_sentences.append(sentence)

    return "".join(processed_sentences)
