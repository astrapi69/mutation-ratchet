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

/**
 * How strictly a {@code check} treats the three kinds of difference between a report and a baseline
 * file.
 * <p>
 * {@link #STRICT} fails on every difference: a mutant that is no longer detected, one that is gone
 * from the report, and a new one that is detected. That is the default and the behaviour since the
 * first release.
 * <p>
 * {@link #LENIENT} fails only on a mutant that is no longer detected: a regression. Code that was
 * deleted ({@code gone from the report}) and newly covered code ({@code new and detected}) are
 * reported as information but do not fail the check. That is useful during legitimate refactorings
 * and deletions.
 */
public enum Strictness
{

	/** Every difference fails the check: the default, unchanged behaviour since 1.0.0 */
	STRICT,

	/** Only a mutant that is no longer detected fails the check; deletions and new code do not */
	LENIENT
}
