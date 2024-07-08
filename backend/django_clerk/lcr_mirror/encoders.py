import json
from pygments import highlight
from pygments.lexers import JsonLexer
from pygments.formatters import HtmlFormatter

from django.core.serializers.json import DjangoJSONEncoder
from django.utils.safestring import mark_safe

class PrettyJSONEncoder(DjangoJSONEncoder):

    def encode(self, o):
        # Convert the data to sorted, indented JSON
        response = json.dumps(o, sort_keys=True, indent=2)

        # Truncate the data. Alter as needed
        # response = response[:5000]

        # Get the Pygments formatter
        # formatter = HtmlFormatter(style='monokai')

        # Highlight the data
        # response = highlight(response, JsonLexer(), formatter)

        # Get the stylesheet
        # style = "<style>" + formatter.get_style_defs() + "</style>"

        # Safe the output
        # return mark_safe(style + response)
        return mark_safe(response)
