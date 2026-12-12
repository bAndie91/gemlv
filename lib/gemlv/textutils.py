#!/usr/bin/env python
# -*- coding: utf-8 -*-

import re

def list2text(l):
	return ''.join(map(lambda x: x+'\n', l))

def human_size(x, suffix='B', decimals=1):
	prefixa = ['', 'K', 'M', 'G']
	for prefixum in prefixa:
		if abs(x) < 1024.0 or prefixum == prefixa[-1]:
			return '%.*f %s%s' % (decimals, x, prefixum, suffix)
		x /= 1024.0

def human_duration(seconds):
	seconds = int(round(seconds))
	if seconds >= 3600:
		return '%d:%02d:%02d' % (seconds // 3600, seconds % 3600 // 60, seconds % 60)
	return '%d:%02d' % (seconds // 60, seconds % 60)

# email.utils.unquote() doesn't properly de-backslash-ify in email module 4.0.3
def unquote_header_parameter(s):
    """Remove quotes from a string."""
    if len(s) > 1:
        if s.startswith('"') and s.endswith('"'):
        	return re.sub(r'\\([\\"])', lambda m: m.group(1), s[1:-1])
        if s.startswith('<') and s.endswith('>'):
            return s[1:-1]
    return s

def shorturl(url, maxlength=72):
	if len(url) > maxlength:
		return url[0:maxlength-1] + '…'
	else:
		return None

def wildcardmatch(subject, pattern):
	from fnmatch import fnmatch
	return fnmatch(subject.lower(), pattern.lower())

def truish(x):
	return(str(x).lower() in ['yes', '1', 'true', 'on'])

def noaccent(s):
	# from unidecode import unidecode; return unidecode(s)
	import unicodedata
	# Nonspacing_Mark = 'Mn'
	# ... if unicodedata.category(c) != Nonspacing_Mark
	return ''.join([c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)])

class Regexp(str):
	pass

def laxsplit(inpt, delimiter, output_count):
	if isinstance(delimiter, Regexp):
		chunks = re.split(delimiter, inpt, output_count-1)
	else:
		chunks = inpt.split(delimiter, output_count-1)
	return (chunks + [None]*output_count)[:output_count]
