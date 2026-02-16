from django import template
from django.db.models import Avg
from django.utils.safestring import mark_safe
from decimal import Decimal, InvalidOperation
import json
import logging

register = template.Library()
logger = logging.getLogger(__name__)

@register.filter
def mul(value, arg):
    """
    Multiplies the value by the argument.
    Usage: {{ value|mul:10 }}
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter  
def div(value, arg):
    """
    Divides the value by the argument.
    Usage: {{ value|div:10 }}
    """
    try:
        divisor = float(arg)
        if divisor == 0:
            return 0
        return float(value) / divisor
    except (ValueError, TypeError, ZeroDivisionError):
        return 0

@register.filter
def percentage(value, total):
    """
    Calculates percentage of value relative to total.
    Usage: {{ sections_with_embeddings|percentage:total_sections }}
    """
    try:
        total_float = float(total)
        if total_float == 0:
            return 0
        return (float(value) / total_float) * 100
    except (ValueError, TypeError, ZeroDivisionError):
        return 0

@register.filter
def safe_divide(numerator, denominator):
    """
    Safely divides two numbers, returning 0 if denominator is 0.
    Usage: {{ value1|safe_divide:value2 }}
    """
    try:
        denom = float(denominator)
        if denom == 0:
            return 0
        return float(numerator) / denom
    except (ValueError, TypeError):
        return 0

@register.filter
def to_int(value):
    """
    Converts value to integer.
    Usage: {{ value|to_int }}
    """
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0

@register.filter
def to_float(value):
    """
    Converts value to float.
    Usage: {{ value|to_float }}
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0

@register.filter
def abs_value(value):
    """
    Returns absolute value.
    Usage: {{ value|abs_value }}
    """
    try:
        return abs(float(value))
    except (ValueError, TypeError):
        return 0

@register.filter
def subtract(value, arg):
    """
    Subtracts arg from value.
    Usage: {{ value|subtract:10 }}
    """
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def add_float(value, arg):
    """
    Adds two float values (Django's add filter sometimes has issues with floats).
    Usage: {{ value|add_float:0.5 }}
    """
    try:
        return float(value) + float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def round_to(value, decimals):
    """
    Rounds value to specified decimal places.
    Usage: {{ value|round_to:2 }}
    """
    try:
        return round(float(value), int(decimals))
    except (ValueError, TypeError):
        return 0

@register.filter
def format_duration(seconds):
    """
    Formats seconds into human readable duration.
    Usage: {{ processing_time|format_duration }}
    """
    try:
        seconds = float(seconds)
        if seconds < 1:
            return f"{seconds:.3f}s"
        elif seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{hours}h {minutes}m"
    except (ValueError, TypeError):
        return "0s"

@register.filter
def truncate_middle(value, max_length):
    """
    Truncates string in the middle with ellipsis.
    Usage: {{ long_string|truncate_middle:50 }}
    """
    try:
        value = str(value)
        max_length = int(max_length)
        if len(value) <= max_length:
            return value
        
        if max_length <= 3:
            return "..."
            
        # Calculate how many characters to show on each side
        side_length = (max_length - 3) // 2
        left_part = value[:side_length]
        right_part = value[-side_length:] if side_length > 0 else ""
        
        return f"{left_part}...{right_part}"
    except (ValueError, TypeError):
        return str(value)

@register.filter
def dict_get(dictionary, key):
    """
    Gets value from dictionary by key.
    Usage: {{ my_dict|dict_get:"key_name" }}
    """
    try:
        return dictionary.get(key, '')
    except (AttributeError, TypeError):
        return ''

@register.filter
def list_get(list_obj, index):
    """
    Gets item from list by index.
    Usage: {{ my_list|list_get:0 }}
    """
    try:
        return list_obj[int(index)]
    except (IndexError, ValueError, TypeError):
        return ''

@register.filter
def attr(obj, attr_name):
    """
    Gets attribute from object.
    Usage: {{ object|attr:"attribute_name" }}
    """
    try:
        return getattr(obj, attr_name, '')
    except (AttributeError, TypeError):
        return ''

@register.filter
def model_name(obj):
    """
    Gets model name from object.
    Usage: {{ object|model_name }}
    """
    try:
        return obj._meta.model_name
    except AttributeError:
        return ''

@register.filter
def app_label(obj):
    """
    Gets app label from model object.
    Usage: {{ object|app_label }}
    """
    try:
        return obj._meta.app_label
    except AttributeError:
        return ''

@register.filter
def format_file_size(bytes_value):
    """
    Formats file size in bytes to human readable format.
    Alternative to Django's filesizeformat with more control.
    Usage: {{ file_size|format_file_size }}
    """
    try:
        bytes_value = float(bytes_value)
        
        if bytes_value < 1024:
            return f"{int(bytes_value)} B"
        elif bytes_value < 1024 ** 2:
            return f"{bytes_value / 1024:.1f} KB"
        elif bytes_value < 1024 ** 3:
            return f"{bytes_value / (1024 ** 2):.1f} MB"
        elif bytes_value < 1024 ** 4:
            return f"{bytes_value / (1024 ** 3):.1f} GB"
        else:
            return f"{bytes_value / (1024 ** 4):.1f} TB"
    except (ValueError, TypeError):
        return "0 B"

@register.filter
def query_highlight(text, query_terms):
    """
    Highlights query terms in text.
    Usage: {{ text|query_highlight:search_query }}
    """
    try:
        if not query_terms:
            return text
            
        import re
        
        # Split query into terms
        terms = str(query_terms).split()
        text = str(text)
        
        for term in terms:
            if len(term) > 2:  # Only highlight terms longer than 2 chars
                pattern = re.compile(re.escape(term), re.IGNORECASE)
                text = pattern.sub(f'<mark>{term}</mark>', text)
        
        return mark_safe(text)
    except (AttributeError, TypeError):
        return text

@register.filter
def similarity_color(score):
    """
    Returns CSS color class based on similarity score.
    Usage: {{ similarity_score|similarity_color }}
    """
    try:
        score = float(score)
        if score >= 0.8:
            return "text-success"  # Green
        elif score >= 0.6:
            return "text-warning"  # Orange  
        elif score >= 0.4:
            return "text-info"     # Blue
        else:
            return "text-muted"    # Gray
    except (ValueError, TypeError):
        return "text-muted"

@register.filter
def similarity_badge_color(score):
    """
    Returns Material Design chip color based on similarity score.
    Usage: {{ similarity_score|similarity_badge_color }}
    """
    try:
        score = float(score)
        if score >= 0.8:
            return "background-color: rgba(76, 175, 80, 0.1);"  # Green
        elif score >= 0.6:
            return "background-color: rgba(255, 193, 7, 0.1);"   # Amber
        elif score >= 0.4:
            return "background-color: rgba(33, 150, 243, 0.1);"  # Blue
        else:
            return "background-color: rgba(158, 158, 158, 0.1);" # Gray
    except (ValueError, TypeError):
        return "background-color: rgba(158, 158, 158, 0.1);"

@register.filter
def progress_color(percentage):
    """
    Returns progress bar color based on percentage.
    Usage: {{ progress|progress_color }}
    """
    try:
        percentage = float(percentage)
        if percentage >= 80:
            return "#4caf50"    # Green
        elif percentage >= 60:
            return "#ff9800"    # Orange
        elif percentage >= 40:
            return "#2196f3"    # Blue
        else:
            return "#f44336"    # Red
    except (ValueError, TypeError):
        return "#9e9e9e"       # Gray

@register.filter
def json_pretty(value):
    """
    Pretty prints JSON with proper formatting.
    Usage: {{ json_data|json_pretty }}
    """
    try:
        import json
        if isinstance(value, str):
            data = json.loads(value)
        else:
            data = value
        return mark_safe(f"<pre>{json.dumps(data, indent=2)}</pre>")
    except (json.JSONDecodeError, TypeError):
        return str(value)

@register.filter
def status_icon(status):
    """
    Returns Material Design icon based on status.
    Usage: {{ job.status|status_icon }}
    """
    status_icons = {
        'completed': 'check_circle',
        'failed': 'error',
        'running': 'hourglass_empty',
        'pending': 'schedule',
        'cancelled': 'cancel',
        'success': 'check_circle',
        'error': 'error',
        'warning': 'warning',
        'info': 'info',
    }
    return status_icons.get(str(status).lower(), 'help')

# ALTERNATE
# @register.filter
# def status_icon(status):
#     """
#     Get Material Symbols icon for different statuses
#     """
#     icon_map = {
#         'completed': 'check_circle',
#         'running': 'play_circle',
#         'pending': 'schedule',
#         'failed': 'error',
#         'cancelled': 'cancel',
#         'success': 'check_circle',
#         'error': 'error',
#         'warning': 'warning',
#         'info': 'info'
#     }
    
#     return icon_map.get(str(status).lower(), 'help')


@register.filter
def status_color(status):
    """
    Returns color based on status.
    Usage: {{ job.status|status_color }}
    """
    status_colors = {
        'completed': '#4caf50',   # Green
        'success': '#4caf50',     # Green
        'failed': '#f44336',      # Red
        'error': '#f44336',       # Red
        'running': '#2196f3',     # Blue
        'pending': '#ff9800',     # Orange
        'warning': '#ff9800',     # Orange
        'cancelled': '#9e9e9e',   # Gray
        'info': '#2196f3',        # Blue
    }
    return status_colors.get(str(status).lower(), '#9e9e9e')


# ALTERNATE
# @register.filter
# def status_color(status):
#     """
#     Get Material Design color token for different statuses
#     """
#     color_map = {
#         'completed': 'tertiary',
#         'running': 'primary',
#         'pending': 'secondary',
#         'failed': 'error',
#         'cancelled': 'outline',
#         'success': 'tertiary',
#         'error': 'error',
#         'warning': 'secondary',
#         'info': 'primary'
#     }
    
#     return color_map.get(str(status).lower(), 'outline')

@register.filter
def product_type_icon(product_type):
    """
    Returns icon based on OpenShift product type.
    Usage: {{ source.product_type|product_type_icon }}
    """
    icons = {
        'openshift-container-platform': 'view_in_ar',
        'openshift-online': 'cloud',
        'openshift-dedicated': 'security',
        'rosa': 'aws',  # Red Hat OpenShift Service on AWS
        'microshift': 'memory',
        'okd': 'open_source',
        'operators': 'extension',
        'service-mesh': 'hub',
        'serverless': 'functions',
    }
    return icons.get(str(product_type).lower(), 'description')

@register.filter
def word_count_badge(count):
    """
    Returns appropriate badge style for word count.
    Usage: {{ section.word_count|word_count_badge }}
    """
    try:
        count = int(count)
        if count > 1000:
            return "background-color: rgba(76, 175, 80, 0.1);"  # Green - Long
        elif count > 500:
            return "background-color: rgba(33, 150, 243, 0.1);" # Blue - Medium
        elif count > 100:
            return "background-color: rgba(255, 193, 7, 0.1);"  # Amber - Short
        else:
            return "background-color: rgba(158, 158, 158, 0.1);"# Gray - Very short
    except (ValueError, TypeError):
        return "background-color: rgba(158, 158, 158, 0.1);"

# Register additional simple filters
@register.filter
def range_filter(value):
    """
    Creates a range from 0 to value.
    Usage: {% for i in max_pages|range_filter %}
    """
    try:
        return range(int(value))
    except (ValueError, TypeError):
        return range(0)

@register.filter
def get_item(dictionary, key):
    """
    Template filter version of dict.get()
    Usage: {{ mydict|get_item:"key" }}
    """
    return dictionary.get(key)

# Mathematical operation shortcuts for common calculations
@register.filter
def percent_of(value, total):
    """
    Shortcut for calculating percentage with proper formatting.
    Usage: {{ value|percent_of:total }}
    Returns: "75.5%" or "0%"
    """
    try:
        total_val = float(total)
        if total_val == 0:
            return "0%"
        percentage = (float(value) / total_val) * 100
        return f"{percentage:.1f}%"
    except (ValueError, TypeError, ZeroDivisionError):
        return "0%"

@register.filter
def avg_similarity(queryset):
    """
    Calculate the average similarity score for a queryset of QueryResult objects.
    
    Usage in template:
    {% with avg_similarity=query.queryresult_set.all|avg_similarity %}
        {% if avg_similarity %}
            {{ avg_similarity|floatformat:3 }}
        {% endif %}
    {% endwith %}
    """
    if not queryset:
        return None
    
    try:
        # Calculate average similarity score
        avg_score = queryset.aggregate(avg_score=Avg('similarity_score'))['avg_score']
        return avg_score if avg_score is not None else 0.0
    except Exception:
        return None

@register.filter
def truncatechars(value, arg):
    """
    Truncate a string after a certain number of characters.
    """
    try:
        length = int(arg)
        if len(value) <= length:
            return value
        return value[:length] + '...'
    except (ValueError, TypeError):
        return value

@register.filter
def timesince_short(value):
    """
    Return a short version of timesince (e.g., "2h" instead of "2 hours")
    """
    from django.utils.timesince import timesince
    
    if not value:
        return ""
    
    time_str = timesince(value).split(',')[0]  # Get first part only
    
    # Replace common words with abbreviations
    replacements = {
        'minute': 'min',
        'minutes': 'min',
        'hour': 'h',
        'hours': 'h',
        'day': 'd',
        'days': 'd',
        'week': 'w',
        'weeks': 'w',
        'month': 'mo',
        'months': 'mo',
        'year': 'y',
        'years': 'y'
    }
    
    for full, short in replacements.items():
        time_str = time_str.replace(full, short)
    
    return time_str

@register.filter
def floatformat(value, decimal_places=2):
    """
    Format a float to specified decimal places
    """
    try:
        if value is None:
            return "0"
        return f"{float(value):.{decimal_places}f}"
    except (ValueError, TypeError):
        return str(value)

@register.filter
def formatduration(value):
    """
    Format a duration in seconds to human readable format
    """
    try:
        seconds = float(value)
        if seconds < 1:
            return f"{seconds*1000:.0f}ms"
        elif seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f}min"
        else:
            hours = seconds / 3600
            return f"{hours:.1f}h"
    except (ValueError, TypeError):
        return str(value)

@register.filter
def slice_words(value, arg):
    """
    Slice a string by words instead of characters
    """
    try:
        limit = int(arg)
        words = str(value).split()
        if len(words) <= limit:
            return value
        return ' '.join(words[:limit]) + '...'
    except (ValueError, TypeError):
        return value

@register.filter
def filesizeformat(bytes_value):
    """
    Format a file size in bytes to human readable format
    """
    try:
        bytes_value = float(bytes_value)
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"
    except (ValueError, TypeError):
        return str(bytes_value)

@register.filter
def json_encode(value):
    """
    Encode a Python object as JSON for use in JavaScript
    """
    return mark_safe(json.dumps(value))

# @register.filter
# def escapejs(value):
#     """
#     Escape JavaScript string for safe use in templates
#     """
#     from django.utils.html import escapejs as django_escapejs
#     return django_escapejs(value)

@register.simple_tag
def query_stats(query_log):
    """
    Get comprehensive stats for a query log entry
    
    Usage: {% query_stats query as stats %}
    """
    results = query_log.queryresult_set.all()
    
    if not results:
        return {
            'total_sections': 0,
            'avg_similarity': 0.0,
            'max_similarity': 0.0,
            'min_similarity': 0.0,
            'used_sections': 0
        }
    
    similarities = [r.similarity_score for r in results if r.similarity_score is not None]
    
    return {
        'total_sections': len(results),
        'avg_similarity': sum(similarities) / len(similarities) if similarities else 0.0,
        'max_similarity': max(similarities) if similarities else 0.0,
        'min_similarity': min(similarities) if similarities else 0.0,
        'used_sections': len([r for r in results if r.used_in_response])
    }

@register.inclusion_tag('rag/partials/similarity_bar.html')
def similarity_bar(score, max_score=1.0, width="100px"):
    """
    Render a similarity score as a progress bar
    
    Usage: {% similarity_bar result.similarity_score %}
    """
    try:
        percentage = (float(score) / float(max_score)) * 100
        return {
            'score': score,
            'percentage': min(100, max(0, percentage)),
            'width': width
        }
    except (ValueError, TypeError):
        return {
            'score': 0,
            'percentage': 0,
            'width': width
        }


@register.simple_tag
def product_icon(product_type):
    """
    Get appropriate icon for different OpenShift product types
    """
    icon_map = {
        'openshift-container-platform': 'deployed_code',
        'openshift-dedicated': 'cloud',
        'openshift-online': 'public',
        'rosa': 'cloud_queue',
        'microshift': 'memory',
        'kubernetes': 'hub',
        'operators': 'extension',
        'architecture': 'architecture',
        'installation': 'download',
        'networking': 'network_node',
        'storage': 'storage',
        'security': 'security',
        'observability': 'monitoring'
    }
    
    return icon_map.get(str(product_type).lower(), 'description')

@register.filter
def add_class(field, css_class):
    """
    Add CSS class to a form field
    """
    return field.as_widget(attrs={'class': css_class})

@register.filter
def multiply(value, multiplier):
    """
    Multiply two values
    """
    try:
        return float(value) * float(multiplier)
    except (ValueError, TypeError):
        return 0

@register.filter
def percentage(value, total):
    """
    Calculate percentage
    """
    try:
        if float(total) == 0:
            return 0
        return (float(value) / float(total)) * 100
    except (ValueError, TypeError):
        return 0