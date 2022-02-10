from django import template


register = template.Library()


@register.inclusion_tag('header_js.html', takes_context=True)
def patch_header(context):
    sessionid = context['request'].session.session_key
    return {'xsessionid': sessionid}
