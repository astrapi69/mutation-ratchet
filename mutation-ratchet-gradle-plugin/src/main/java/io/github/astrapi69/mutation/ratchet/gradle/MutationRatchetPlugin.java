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

import java.util.Collections;
import java.util.concurrent.Callable;

import org.gradle.api.Plugin;
import org.gradle.api.Project;
import org.gradle.api.tasks.TaskContainer;

import io.github.astrapi69.mutation.ratchet.Strictness;

/**
 * The ratchet for mutation testing with PIT as two tasks of a build: {@value #CHECK_TASK} fails
 * when the detected mutants of PIT's report are not the lines of the baseline file in the
 * repository, and {@value #UPDATE_TASK} rewrites that file from the report.
 * <p>
 * The plugin does not run PIT and does not need the plugin that does. Neither task depends on a run
 * of PIT, so a check can read the report of a run that is over. When a task named {@code pitest} is
 * in the same call, as the plugin {@code info.solidsoft.pitest} names its own, both tasks run after
 * it.
 * <p>
 * Where the report and the baseline file are is set in the build script, as {@code mutationRatchet
 * { report = ...; baseline = ... }}; see {@link MutationRatchetExtension}
 */
public class MutationRatchetPlugin implements Plugin<Project>
{

	/** The name of the extension in the build script */
	public static final String EXTENSION = "mutationRatchet";

	/** The name of the task that checks */
	public static final String CHECK_TASK = "mutationRatchetCheck";

	/** The name of the task that rewrites the baseline file */
	public static final String UPDATE_TASK = "mutationRatchetUpdate";

	/** The name of the task that runs PIT, as the plugin info.solidsoft.pitest names it */
	static final String PITEST_TASK = "pitest";

	/** The group the tasks are listed under */
	static final String GROUP = "verification";

	/** Made by Gradle where a build applies the plugin */
	public MutationRatchetPlugin()
	{
	}

	@Override
	public void apply(Project project)
	{
		MutationRatchetExtension extension = project.getExtensions().create(EXTENSION,
			MutationRatchetExtension.class);
		extension.getReport().convention(
			project.getLayout().getBuildDirectory().file("reports/pitest/mutations.xml"));
		extension.getBaseline()
			.convention(project.getLayout().getProjectDirectory().file("mutation-baseline.txt"));
		extension.getStrictness().convention(Strictness.STRICT);

		// as a person types it: the name alone in the root project, the path in any other
		String rewriteCall = "./gradlew "
			+ (project.getParent() == null ? "" : project.getPath() + ":") + UPDATE_TASK;
		TaskContainer tasks = project.getTasks();
		// asked for when the tasks of a call are put in order; a look at the names makes no task
		Callable<Object> pitest = () -> tasks.getNames().contains(PITEST_TASK)
			? tasks.named(PITEST_TASK)
			: Collections.emptyList();

		tasks.register(CHECK_TASK, MutationRatchetCheck.class, task -> {
			task.setDescription("Fails when the detected mutants of PIT's report are not the "
				+ "lines of the baseline file.");
			configure(task, extension, rewriteCall, pitest);
		});
		tasks.register(UPDATE_TASK, MutationRatchetUpdate.class, task -> {
			task.setDescription("Rewrites the baseline file from PIT's report: accepts the "
				+ "detected mutants of the run as the new state.");
			configure(task, extension, rewriteCall, pitest);
		});
	}

	private static void configure(MutationRatchetTask task, MutationRatchetExtension extension,
		String rewriteCall, Callable<Object> pitest)
	{
		task.setGroup(GROUP);
		task.getReport().convention(extension.getReport());
		task.getBaseline().convention(extension.getBaseline());
		task.getRewriteCall().convention(rewriteCall);
		task.getStrictness().convention(extension.getStrictness());
		task.mustRunAfter(pitest);
	}
}
