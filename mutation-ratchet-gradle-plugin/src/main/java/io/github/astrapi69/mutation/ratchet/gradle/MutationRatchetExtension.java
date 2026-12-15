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
package io.github.astrapi69.mutation.ratchet.gradle;

import org.gradle.api.file.RegularFileProperty;
import org.gradle.api.provider.Property;

import io.github.astrapi69.mutation.ratchet.Strictness;

/**
 * What a build script sets for the ratchet, as {@code mutationRatchet { ... }}: where PIT's report
 * is, where the baseline file is, and how strictly a check treats differences. Both tasks of the
 * plugin take their places from here
 */
public abstract class MutationRatchetExtension
{

	/** Made by Gradle when the plugin is applied; a build script only sets its properties */
	public MutationRatchetExtension()
	{
	}

	/**
	 * PIT's report, the file {@code mutations.xml}. Unless set, it is
	 * {@code build/reports/pitest/mutations.xml}: there the plugin {@code info.solidsoft.pitest}
	 * lets PIT write it, once its output formats hold XML and its reports are not time-stamped
	 *
	 * @return the place of the report
	 */
	public abstract RegularFileProperty getReport();

	/**
	 * The baseline file, which belongs into the repository. Unless set, it is
	 * {@code mutation-baseline.txt} in the directory of the project
	 *
	 * @return the place of the baseline file
	 */
	public abstract RegularFileProperty getBaseline();

	/**
	 * How strictly a check treats the difference between the report and the baseline file:
	 * {@link Strictness#STRICT} (the default) fails on every difference; {@link Strictness#LENIENT}
	 * fails only on a mutant that is no longer detected, and reports deletions and newly detected
	 * mutants as information.
	 *
	 * @return the strictness of the check
	 */
	public abstract Property<Strictness> getStrictness();
}
