#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Rank text lines against a user typed search query. No GUI or third party dependencies.

Every whitespace separated word of the query must match the line (AND), and a
word is matched in the best of these tiers. A hit of a better tier always ranks
above any hit of a worse tier, wherever it is in the line:

	0. the line starts with the word
	1. the word starts a word of the line (words are delimited by space, '<', '.', '@', '-', '_', ...)
	2. the word is found inside a word of the line
	3. the characters of the word are found in order, with limited gaps (jsmith -> John Smith)
	4. a word of the line is similar to the word, up to a typo (garsia -> Garcia)

Within a tier, the further left the match is, the better. Equally good hits are
ordered alphabetically (ignoring case and accents).
Case and accents are ignored. Subsequence and typo matching is not tried for
very short words, so a short query like "ab" does not match everything.

	for key, text, ranges in search('ab', ['Bob Tabby <bob@x.io>', 'Abel <abel@x.io>']):
		...  # yields 'Abel <abel@x.io>' first (match at the start), then 'Bob Tabby <bob@x.io>' (match inside a word)

Texts and queries may be unicode or UTF-8 encoded bytes. The returned ranges
are (start, end) character positions in the *decoded* text.
"""
from __future__ import unicode_literals
import unicodedata

BOUNDARY = frozenset(' \t<>()[]"\',;:.@-_/+')

# lower is better
TIER_PREFIX, TIER_WORD, TIER_INNER, TIER_SUBSEQUENCE, TIER_TYPO = range(5)

SUBSEQUENCE_MIN_LENGTH = 3
TYPO_MIN_LENGTH = 4
TYPO_LONG_LENGTH = 8  # from this length on, two typos are tolerated instead of one


def decode(s):
	if isinstance(s, bytes):
		return s.decode('utf-8', 'replace')
	return s


def fold(s):
	"""Lowercase and strip the accents, keeping the number of characters (so positions stay valid in the original)."""
	out = []
	for ch in s:
		base = unicodedata.normalize('NFKD', ch)[:1] or ch
		low = base.lower()
		out.append(low if len(low) == 1 else base)
	return ''.join(out)


def words_of(text):
	"""Return the (start, end) positions of the words of text."""
	words, start = [], None
	for pos, ch in enumerate(text):
		if ch in BOUNDARY:
			if start is not None:
				words.append((start, pos))
				start = None
		elif start is None:
			start = pos
	if start is not None:
		words.append((start, len(text)))
	return words


def edit_distance(a, b, limit):
	"""Damerau-Levenshtein distance (with adjacent transpositions), or limit+1 as soon as it is known to exceed the limit."""
	if abs(len(a) - len(b)) > limit:
		return limit + 1
	prev2, prev = None, list(range(len(b) + 1))
	for i in range(1, len(a) + 1):
		cur = [i] + [0] * len(b)
		for j in range(1, len(b) + 1):
			cost = 0 if a[i-1] == b[j-1] else 1
			cur[j] = min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + cost)
			if i > 1 and j > 1 and a[i-1] == b[j-2] and a[i-2] == b[j-1]:
				cur[j] = min(cur[j], prev2[j-2] + 1)
		if min(cur) > limit:
			return limit + 1
		prev2, prev = prev, cur
	return prev[-1]


def match_substring(word, text):
	pos = text.find(word)
	if pos < 0:
		return None
	end = pos + len(word)
	if pos == 0:
		return (TIER_PREFIX, 0, [(pos, end)])
	first = pos
	while pos >= 0:
		if text[pos-1] in BOUNDARY:
			return (TIER_WORD, pos, [(pos, pos + len(word))])
		pos = text.find(word, pos + 1)
	return (TIER_INNER, first, [(first, first + len(word))])


def match_subsequence(word, text):
	if len(word) < SUBSEQUENCE_MIN_LENGTH:
		return None
	best = None
	for start in range(len(text)):
		if text[start] != word[0]:
			continue
		found = [start]
		for ch in word[1:]:
			pos = text.find(ch, found[-1] + 1)
			if pos < 0:
				break
			found.append(pos)
		else:
			gaps = found[-1] - found[0] + 1 - len(word)
			if gaps > len(word):
				continue
			at_word_start = start == 0 or text[start-1] in BOUNDARY
			cost = gaps * 2 + start + (0 if at_word_start else 3)
			if best is None or cost < best[1]:
				best = (TIER_SUBSEQUENCE, cost, [(pos, pos + 1) for pos in found])
	return best


def match_typo(word, text, words):
	if len(word) < TYPO_MIN_LENGTH:
		return None
	limit = 2 if len(word) >= TYPO_LONG_LENGTH else 1
	best = None
	for start, end in words:
		candidate = text[start:end]
		# compare to the whole word, and to its beginning too as the user may be still typing
		dist = min(edit_distance(word, candidate, limit), edit_distance(word, candidate[:len(word)], limit))
		cost = dist * 1000 + start
		if dist <= limit and (best is None or cost < best[1]):
			best = (TIER_TYPO, cost, [(start, end)])
	return best


def match_word(word, text, words):
	"""Return the (tier, cost, ranges) of the best match of one query word in the (folded) text, or None."""
	return match_substring(word, text) or match_subsequence(word, text) or match_typo(word, text, words)


def score(query, text):
	"""
	Return None if text does not match query, otherwise a (key, ranges) tuple.
	Sort the matching texts by key ascending to get the best matches first.
	"""
	text = decode(text)
	folded = fold(text)
	words = words_of(folded)
	tiers = costs = 0
	ranges = []
	for word in fold(decode(query)).split():
		hit = match_word(word, folded, words)
		if hit is None:
			return None
		tiers += hit[0]
		costs += hit[1]
		ranges.extend(hit[2])
	return ((tiers, costs, folded), merge_ranges(ranges))


def merge_ranges(ranges):
	"""Sort (start, end) ranges and merge the overlapping or adjacent ones."""
	merged = []
	for start, end in sorted(ranges):
		if merged and start <= merged[-1][1]:
			merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
		else:
			merged.append((start, end))
	return merged


def search(query, texts):
	"""Return the matching texts as a list of (key, text, ranges), best first."""
	hits = []
	for text in texts:
		hit = score(query, text)
		if hit is not None:
			hits.append((hit[0], text, hit[1]))
	hits.sort(key=lambda hit: hit[0])
	return hits
