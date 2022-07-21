from django import template

import bitrixapp.utils

register = template.Library()


@register.simple_tag(takes_context=True)
def update_query_params(context, url=None, **kwargs):
    if url is None:
        url_before = context['request'].get_full_path()
    else:
        url_before = url
    url_after = bitrixapp.utils.update_query_params(url_before, **kwargs)
    return url_after
