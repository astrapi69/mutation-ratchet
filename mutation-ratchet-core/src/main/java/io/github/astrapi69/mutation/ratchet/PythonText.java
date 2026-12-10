/**
 * The MIT License
 *
 * Copyright (C) 2026 Asterios Raptis
 *
 * Permission is hereby granted, free of charge, to any person obtaining
 * a copy of this software and associated documentation files (the
 * "Software"), to deal in the Software without restriction, including
 * without limitation the rights to use, copy, modify, merge, publish,
 * distribute, sublicense, and/or sell copies of the Software, and to
 * permit persons to whom the Software is furnished to do so, subject to
 * the following conditions:
 *
 * The above copyright notice and this permission notice shall be
 * included in all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
 * EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
 * MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
 * NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
 * LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
 * OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION
 * WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
 */
package io.github.astrapi69.mutation.ratchet;

import java.util.Comparator;

/**
 * Text as the script handles it, which is as Python handles it: what counts as white space, and the
 * order of two strings. The JDK's own notions are not these. {@link Character#isWhitespace} leaves
 * out the no-break spaces, and {@link String#compareTo} orders by UTF-16 code unit, which puts the
 * characters above U+FFFF before those from U+E000 to U+FFFF.
 */
final class PythonText
{

	/** The order of Python's {@code sorted} for strings: by code point. */
	static final Comparator<String> BY_CODE_POINT = PythonText::compare;

	private PythonText()
	{
	}

	/**
	 * Whether Python's {@code str.split} and {@code str.strip} take the character for white space.
	 * All of these are in the basic plane, so a char is enough.
	 */
	static boolean isSpace(char c)
	{
		return c >= 0x09 && c <= 0x0D || c >= 0x1C && c <= 0x20 || c == 0x85 || c == 0xA0
			|| c == 0x1680 || c >= 0x2000 && c <= 0x200A || c == 0x2028 || c == 0x2029
			|| c == 0x202F || c == 0x205F || c == 0x3000;
	}

	/** Python's {@code text.strip()}: the text without the white space at its ends. */
	static String strip(String text)
	{
		int start = 0;
		int end = text.length();
		while (start < end && isSpace(text.charAt(start)))
		{
			start++;
		}
		while (end > start && isSpace(text.charAt(end - 1)))
		{
			end--;
		}
		return text.substring(start, end);
	}

	/**
	 * Python's {@code " ".join(text.split())}: the words of the text with one space between them, a
	 * word being what stands between white space.
	 */
	static String words(String text)
	{
		StringBuilder words = new StringBuilder(text.length());
		boolean afterAWord = false;
		for (int index = 0; index < text.length(); index++)
		{
			char c = text.charAt(index);
			if (isSpace(c))
			{
				afterAWord = words.length() > 0;
			}
			else
			{
				if (afterAWord)
				{
					words.append(' ');
					afterAWord = false;
				}
				words.append(c);
			}
		}
		return words.toString();
	}

	private static int compare(String one, String other)
	{
		int inOne = 0;
		int inOther = 0;
		while (inOne < one.length() && inOther < other.length())
		{
			int here = one.codePointAt(inOne);
			int there = other.codePointAt(inOther);
			if (here != there)
			{
				return Integer.compare(here, there);
			}
			inOne += Character.charCount(here);
			inOther += Character.charCount(there);
		}
		return Integer.compare(one.length() - inOne, other.length() - inOther);
	}
}
