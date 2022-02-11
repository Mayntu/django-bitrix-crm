from django import template

import bitrixapp.utils

register = template.Library()


@register.simple_tag(takes_context=True)
def update_query_params(context, **kwargs):
    url_before = context['request'].get_full_path()
    url_after = bitrixapp.utils.update_query_params(url_before, **kwargs)
    return url_after
