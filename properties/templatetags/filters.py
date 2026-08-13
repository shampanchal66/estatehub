from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


def _inr_group(n):
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    groups.insert(0, head)
    return ",".join(groups) + "," + tail


@register.filter
def inr(value):
    if value is None:
        return "—"
    v = float(value)
    if v >= 10000000:
        amt = v / 10000000
        return "₹" + ("%.2f Cr" % amt)
    if v >= 100000:
        amt = v / 100000
        return "₹" + ("%.0f L" % amt)
    return "₹" + _inr_group(v)


@register.filter
def inr_full(value):
    if value is None:
        return "—"
    return "₹" + _inr_group(float(value))


@register.filter
def splitlines(value):
    if not value:
        return []
    return [line.strip() for line in value.splitlines() if line.strip()]
