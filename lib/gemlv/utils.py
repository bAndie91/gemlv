#!/usr/bin/env python2
# -*- coding: utf-8 -*-

from __future__ import absolute_import
import email.utils
import re
import pwd
import os
from gemlv.constants import *
from gemlv.sysutils import warnx
from gemlv.mimetext import MimeDecoded
from gemlv.mimetext import MimeEncoded
import gemlv.mime as mime


def _fix_unquoted_comma(s):
	"""
	Many MUA do not enclose real names which contain comma in double quotes.
	This causes issues in splitting address lines into individual addesses.
	Try to work around this.
	"""
	def repl(m):
		probably_realname = m.group(2)
		probably_realname_norm = probably_realname.strip()
		if probably_realname_norm == '' or probably_realname_norm.startswith(('"', '<')) or probably_realname.find(',')==-1:
			return m.group(0)
		else:
			return '%s "%s" %s' % (m.group(1), probably_realname_norm, m.group(3))  # @notranslate
	return re.sub('(^|,)([^@]+?)(<)', repl, s)

def _fix_noemail_address(s):
	"""
	if the input does not contain '@' or '<' but has space(s), then quote the whole,
	so email.utils.getaddresses() won't cut the string after the first word.
	"""
	if len(s) == 0:
		return s
	if '@' not in s and '<' not in s and ':' not in s and (' ' in s or '\t' in s or '\r' in s or '\n' in s) and s[0] != '"' and s[-1] != '"':
		stock_parser_result = email.utils.getaddresses([s])
		if stock_parser_result[0][0] == '':
			return '"' + re.sub(r'(["\\])', r'\\\1', s) + '"'
	return s

def _getaddresses(array):
	array2 = map(_fix_unquoted_comma, array)
	array2 = map(_fix_noemail_address, array2)
	addresses = email.utils.getaddresses(array2)
	return list([nameaddr for nameaddr in addresses if nameaddr[1] != ''])
	# TODO what break if i return nameaddr[1] == '' address tuples too?

def getaddresslines(array):
	"""
	Arguments
	
		array: list of MIME-encoded strings
	"""
	assert isinstance(array, (list, tuple))
	return map(lambda t: AddressLine(t), _getaddresses(array))

class AddressLine(object):
	"""
	EXAMPLES
	
	# realname is assumed MIME-encoded here, unless it's MimeDecoded().
	AddressLine((realname, email))
	
	# NOT recommended, parseaddr may need some augmentation
	AddressLine(email.utils.parseaddr("John Doe <john@example.net>"))
	
	# recommended, the string has to be MIME-encoded here
	AddressLine("John Doe <john@example.net>")
	
	# you may pass MIME-decoded string this way, if you are sure it's user-consumable
	AddressLine(MimeDecoded("Jörg <jorg@example.net>"))
	"""
	def __init__(self, p, eml=None):
		assert isinstance(p, (tuple, MimeEncoded, MimeDecoded)) or p == ''
		if isinstance(p, tuple):
			if isinstance(p[0], MimeDecoded):
				self.realname = p[0]
			else:
				self.realname = MimeDecoded(mime.decode_header(p[0], eml=eml))
			self.email = p[1]
		else:
			realname_asis, self.email = email.utils.parseaddr(_fix_noemail_address(_fix_unquoted_comma(p)))
			if isinstance(p, MimeDecoded):
				self.realname = realname_asis
			else:
				self.realname = MimeDecoded(mime.decode_header(realname_asis, eml=eml))
		
		self.addressline = email.utils.formataddr((self.realname, self.email))
		# in the full address line, always put email address in angle brackets,
		# even if there is no realname part:
		if not self.addressline.endswith('>') and len(self.addressline) > 0:
			self.addressline = '<' + self.addressline + '>'
		# note that Addressline().email is still only the bare email address
		# without angle brackets.
	def __str__(self):
		return self.addressline
	def __repr__(self):
		return repr(self.addressline)

def decode_mimetext(encoded_text):
	"""
	Takes one or more '=?...?=' tokens or non-encoded substrings and returns the complete decoded string.
	"""
	if encoded_text is None:
		return encoded_text
	plain_str = ' '.join([chunk_str.decode(encoding or 'utf-8', 'replace') for chunk_str, encoding in email.Header.decode_header(encoded_text)])
	return MimeDecoded(plain_str)

def get_gecos_name():
	return re.sub(',.*,.*,.*', '', pwd.getpwuid(os.getuid()).pw_gecos)


def byte_is_identical_qp(b):
	if b == '\r' or b == '\n':
		return True
	if ord(b) < ord(' ') or ord(b) > ord('~') or b == '=':
		return False
	return True

def analyze_for_optimal_encoding(buf):
	"Choose the transfer encoding from Base64 and Quoted-Printable, which produces smaller encoded data for a given clear data."
	# TODO: support yEnc
	
	approx_encoded_size_b64 = len(buf) * 1.37
	approx_encoded_size_qp = sum(map(lambda b: 1 if byte_is_identical_qp(b) else 3, buf))
	# add an extra equal mark and a linefeed for each 76th output byte
	approx_encoded_size_qp += 2 * (approx_encoded_size_qp / 76)
	
	if approx_encoded_size_b64 < approx_encoded_size_qp:
		return 'base64'
	else:
		return 'quoted-printable'

def decode_readably(s, eml):
	# TODO: integrate into gemlv.email module
	encodings = []
	if eml.header[HDR_CT].param['charset'].decoded:
		encodings.append(eml.header[HDR_CT].param['charset'].decoded)
	encodings.extend(os.environ.get('FALLBACK_ENCODINGS', 'utf-8').split(':'))
	for encoding in encodings:
		try:
			s.decode(encoding, 'strict')
			break
		except UnicodeDecodeError:
			encoding = None
	if encoding is None:
		encoding = 'utf-8'
	return s.decode(encoding, 'replace')
