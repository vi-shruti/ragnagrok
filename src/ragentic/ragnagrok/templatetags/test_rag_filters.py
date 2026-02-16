# tests/test_template_filters.py - Unit tests for custom template filters

import unittest
from django.test import TestCase
from django.template import Context, Template
from ragnagrok.templatetags.rag_filters import (
    mul, div, percentage, safe_divide, percent_of, 
    format_duration, truncate_middle, similarity_badge_color,
    status_icon, status_color, word_count_badge
)

class RagFiltersTestCase(TestCase):
    """Test custom template filters for RAG system"""
    
    def test_mul_filter(self):
        """Test multiplication filter"""
        self.assertEqual(mul(10, 5), 50.0)
        self.assertEqual(mul(3.5, 2), 7.0)
        self.assertEqual(mul("invalid", 5), 0)
        self.assertEqual(mul(10, "invalid"), 0)
    
    def test_div_filter(self):
        """Test division filter"""
        self.assertEqual(div(100, 4), 25.0)
        self.assertEqual(div(7, 2), 3.5)
        self.assertEqual(div(10, 0), 0)  # Safe division by zero
        self.assertEqual(div("invalid", 5), 0)
        self.assertEqual(div(10, "invalid"), 0)
    
    def test_percentage_filter(self):
        """Test percentage calculation filter"""
        self.assertEqual(percentage(75, 100), 75.0)
        self.assertEqual(percentage(1, 3), 33.333333333333336)
        self.assertEqual(percentage(10, 0), 0)  # Safe division by zero
        self.assertEqual(percentage("invalid", 100), 0)
    
    def test_safe_divide_filter(self):
        """Test safe division filter"""
        self.assertEqual(safe_divide(10, 2), 5.0)
        self.assertEqual(safe_divide(7, 2), 3.5)
        self.assertEqual(safe_divide(10, 0), 0)  # Safe division by zero
        self.assertEqual(safe_divide("invalid", 5), 0)
    
    def test_percent_of_filter(self):
        """Test percent_of shortcut filter"""
        self.assertEqual(percent_of(75, 100), "75.0%")
        self.assertEqual(percent_of(1, 3), "33.3%")
        self.assertEqual(percent_of(10, 0), "0%")  # Safe division by zero
        self.assertEqual(percent_of("invalid", 100), "0%")
    
    def test_format_duration_filter(self):
        """Test duration formatting filter"""
        self.assertEqual(format_duration(0.5), "0.500s")
        self.assertEqual(format_duration(1.5), "1.5s")
        self.assertEqual(format_duration(65), "1m 5s")
        self.assertEqual(format_duration(3661), "1h 1m")
        self.assertEqual(format_duration("invalid"), "0s")
    
    def test_truncate_middle_filter(self):
        """Test middle truncation filter"""
        text = "This is a very long string that should be truncated"
        result = truncate_middle(text, 20)
        self.assertEqual(len(result), 20)
        self.assertIn("...", result)
        
        # Short text should not be truncated
        short_text = "Short"
        self.assertEqual(truncate_middle(short_text, 20), "Short")
    
    def test_similarity_badge_color_filter(self):
        """Test similarity score color mapping"""
        self.assertIn("rgba(76, 175, 80", similarity_badge_color(0.9))  # Green for high
        self.assertIn("rgba(255, 193, 7", similarity_badge_color(0.7))  # Amber for medium
        self.assertIn("rgba(33, 150, 243", similarity_badge_color(0.5))  # Blue for low
        self.assertIn("rgba(158, 158, 158", similarity_badge_color(0.2))  # Gray for very low
        self.assertIn("rgba(158, 158, 158", similarity_badge_color("invalid"))  # Gray for invalid
    
    def test_status_icon_filter(self):
        """Test status to icon mapping"""
        self.assertEqual(status_icon("completed"), "check_circle")
        self.assertEqual(status_icon("failed"), "error")
        self.assertEqual(status_icon("running"), "hourglass_empty")
        self.assertEqual(status_icon("unknown"), "help")
    
    def test_status_color_filter(self):
        """Test status to color mapping"""
        self.assertEqual(status_color("completed"), "#4caf50")  # Green
        self.assertEqual(status_color("failed"), "#f44336")     # Red
        self.assertEqual(status_color("running"), "#2196f3")    # Blue
        self.assertEqual(status_color("unknown"), "#9e9e9e")    # Gray
    
    def test_word_count_badge_filter(self):
        """Test word count badge color mapping"""
        self.assertIn("rgba(76, 175, 80", word_count_badge(1500))  # Green for long
        self.assertIn("rgba(33, 150, 243", word_count_badge(750))   # Blue for medium
        self.assertIn("rgba(255, 193, 7", word_count_badge(250))    # Amber for short
        self.assertIn("rgba(158, 158, 158", word_count_badge(50))   # Gray for very short

class TemplateIntegrationTestCase(TestCase):
    """Test filters work correctly in Django templates"""
    
    def test_template_math_filters(self):
        """Test mathematical filters in template context"""
        template = Template("{% load rag_filters %}{{ value|mul:10|div:2|floatformat:1 }}")
        context = Context({'value': 5})
        result = template.render(context)
        self.assertEqual(result, "25.0")
    
    def test_template_percentage_filter(self):
        """Test percentage filter in template"""
        template = Template("{% load rag_filters %}{{ numerator|percentage:denominator|floatformat:1 }}%")
        context = Context({'numerator': 75, 'denominator': 100})
        result = template.render(context)
        self.assertEqual(result, "75.0%")
    
    def test_template_percent_of_shortcut(self):
        """Test percent_of shortcut filter in template"""
        template = Template("{% load rag_filters %}{{ numerator|percent_of:denominator }}")
        context = Context({'numerator': 75, 'denominator': 100})
        result = template.render(context)
        self.assertEqual(result, "75.0%")
    
    def test_template_with_built_in_filters(self):
        """Test custom filters work with Django built-ins"""
        template = Template("""
        {% load rag_filters humanize %}
        Duration: {{ time|format_duration }}
        Size: {{ bytes|filesizeformat }}
        Date: {{ date|timesince }} ago
        Text: {{ text|truncatechars:20 }}
        Default: {{ value|default:"N/A" }}
        """)
        
        from datetime import datetime, timedelta
        context = Context({
            'time': 125.5,
            'bytes': 1024000,
            'date': datetime.now() - timedelta(hours=2),
            'text': "This is a long piece of text for testing",
            'value': None
        })
        
        result = template.render(context)
        self.assertIn("2m 5s", result)  # Duration formatting
        self.assertIn("1.0 MB", result)  # File size
        self.assertIn("ago", result)     # Time since
        self.assertIn("This is a long piece", result)  # Truncation
        self.assertIn("N/A", result)     # Default value

# Integration tests with actual model data
class ModelFilterIntegrationTestCase(TestCase):
    """Test filters with actual model instances"""
    
    def setUp(self):
        """Set up test data"""
        # You would create test model instances here
        pass
    
    def test_dashboard_template_calculations(self):
        """Test the dashboard percentage calculations work correctly"""
        template = Template("""
        {% load rag_filters %}
        Coverage: {{ embeddings|percent_of:total }}
        Progress: {{ embeddings|safe_divide:total|floatformat:2 }}
        """)
        
        context = Context({
            'embeddings': 75,
            'total': 100
        })
        
        result = template.render(context)
        self.assertIn("75.0%", result)
        self.assertIn("0.75", result)
    
    def test_query_result_template_formatting(self):
        """Test query result formatting works correctly"""  
        template = Template("""
        {% load rag_filters %}
        <div style="{{ score|similarity_badge_color }}">
            Similarity: {{ score|floatformat:3 }}
        </div>
        <div>
            Duration: {{ duration|format_duration }}
        </div>
        """)
        
        context = Context({
            'score': 0.85,
            'duration': 2.345
        })
        
        result = template.render(context)
        self.assertIn("rgba(76, 175, 80", result)  # Green color for high similarity
        self.assertIn("0.850", result)             # Formatted score
        self.assertIn("2.3s", result)              # Formatted duration

if __name__ == '__main__':
    unittest.main()