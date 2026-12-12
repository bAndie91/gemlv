#!/usr/bin/env python2
# -*- coding: utf-8 -*-

"""
Address list parsing which keeps the whole text of a malformed address.

email.utils.getaddresses() and email.utils.parseaddr() take only the first word of
a phrase which is not followed by an <addr-spec>, eg. "joe at doe dot com" gives
('', 'joe'). The functions here give ('', 'joe at doe dot com') for it,
and the same result as the stdlib ones for anything else.

They mirror Python 2.7's email.utils, which has no strict mode or extra validation.
"""

# the stdlib "email" package must not be shadowed by gemlv.email
from __future__ import absolute_import
from email._parseaddr import AddressList


class LosslessAddressList(AddressList):
	"""
	AddressList.getaddress() reads plist[0], the first word of the phrase, in the two cases
	when no <route-addr>, "@" or ":" follows the phrase, and drops the rest of the words.
	Joining the words into one item makes plist[0] the whole phrase.
	No other branch reads the items one by one: the <route-addr> one only does SPACE.join(plist),
	which gives the same for the joined item.
	A phrase with an empty item (from "", or from an unterminated quote) is left as the stdlib has it,
	because joining would put a stray space into the address.
	"""
	def getphraselist(self):
		plist = AddressList.getphraselist(self)
		if len(plist) > 1 and all(plist):
			plist = [' '.join(plist)]
		return plist


def getaddresses(fieldvalues):
	"drop-in replacement of email.utils.getaddresses()"
	return LosslessAddressList(', '.join(fieldvalues)).addresslist

def parseaddr(addr):
	"drop-in replacement of email.utils.parseaddr()"
	addrs = LosslessAddressList(addr).addresslist
	if not addrs:
		return '', ''
	return addrs[0]
