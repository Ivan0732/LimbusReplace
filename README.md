Select LimbusCompany_Data folder to begin replacement

## Base functionality:

- Move base game translation to new custom translation folder

- Replace common strings with others for translation/wording purposes

- Remove status names to make descriptions significantly shorter (and replace with clickable status icons)

## Possible improvements:

- Better capitalization logic after all replacements (Word order change may result in wrong capitalization)

- Better logic for sentence full-stops (accounting for lower-case symbols)

- More abstract algorithm for \<style> ignoring (now needs separate replace expression)

- Record original translation files edit time to not update unnecessarily

## Configuration:

_**"moveFiles"**_

    "enabled"
        This parameter turns the copying of translation files on or off.

    "sourceTranslation"
        Specifies the folder name of the base translation, for example, "en".

    "translationName"
        Defines the folder name for the new translation.

_**"replaceFilesEnabled"**_

    Enables or disables the replacement of strings in files according to the patterns specified in the "replace" section.
    When true, all specified replacements will be performed.

_**"statuses"**_

    "enabled"
        Activates the collection and replacement of status objects within files.
        Creates regex for "replaceFilesEnabled", so it needs to be enabled.

    "ignoredFiles"
        Specifies files whose contents will not be checked for statuses.

    "spriteFixes"
        Dictionary to manually resolve cases when status id does not match sprite id,
        which results in incorrect representation 

_**"skillTagPersistence"**_

    Determines whether the first words in square brackets (e.g., [On kill]) is treated as a skill tag.
    If true, such tags will not be affected by replacement patterns below and will stay in the beginning of the line.

_**"limitedDirectories"**_

    When true, only files listed in RemoteLocalizeFileList.json will be processed.
    This limits processing to specific categories: skill, passive, buf, buffAbilities,
    keyword, skillTag, egoGifts (in this order).
    When false, all .json files in the translation folder will be processed.

_**"replace"**_

    An array of objects specifying how and where to replace certain strings in translation files.

    Each object contains:
        "fields"
            An array of field names in which replacements should occur.

        "changes"
            An array of replacement rules, each with:

                "from"
                    The string or regular expression pattern to search for.

                "to"
                    The replacement string, which can use groups from the regex if applicable.

                "regex"
                    Boolean indicating whether "from" is a regular expression (will require additional character escaping).

        Can also contain "ignoredFiles" - list of file types where this specific replacement should NOT be applied.
            This allows fine-grained control over which files get which replacements.
            
            Example:
                {
                    "from": "Coin Power",
                    "to": "[PlusCoinValueUp]",
                    "ignoredFiles": ["keyword"]  // Skip for keyword file types
                }
            
            Supported file types: skill, passive, buf, buffAbilities, keyword, egoGifts, skillTag
            
            When a replacement has "ignoredFiles" specified, it will be skipped for files of those types.
            This is useful when you want different behavior for different file categories (e.g., keywords vs skills).
            
            Note: The global "ignoredFiles" in ReplaceRule still works and ignores ALL replacements for listed files.
