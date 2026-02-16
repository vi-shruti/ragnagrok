from django import template

import itertools

register = template.Library()


@register.filter(name='range')
def filter_range(number):
    return range(number)



@register.simple_tag
def increment_counter(counter):
    return next(counter)



@register.simple_tag
def get_counter(start=0):
    return itertools.count(start)


@register.filter
def is_dict(value):
    return isinstance(value, dict)


@register.filter
def get_prefix(level):
    """Returns a prefix based on nesting level"""
    try:
        level = int(level)
        if level <= 1:  # First level has no prefix
            return ""
        # For levels 2 and above, add appropriate number of 'sub_' prefixes
        return "sub_" * (level - 1)
    except (ValueError, TypeError):
        # If level is None or not convertible to int, return empty string
        return ""


@register.filter
def get_item(dictionary, key):
    # print("\n\n Key:\n",key)
    # print("\n\n====================Filter:\nDictionary:\n", dictionary, "\nKey:\n",key)
    return dictionary.get(key)


@register.filter
def get_wiki_id_prefix(counter, prefix=None):
    p = str(counter) if not prefix else f"{prefix}_{counter}"
    return p

