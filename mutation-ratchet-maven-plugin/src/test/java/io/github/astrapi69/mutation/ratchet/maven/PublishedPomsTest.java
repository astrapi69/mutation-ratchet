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
package io.github.astrapi69.mutation.ratchet.maven;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.xpath.XPathFactory;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.w3c.dom.Document;

/**
 * Reads the POM of every publication of this repository, as the build publishes it into the
 * repository in its build directory, and holds it against what a POM has to carry to be taken by
 * Maven Central: the fields the publications of own-display-gradle-plugin carry, which Maven
 * Central took for its release 1.0.
 * <p>
 * The test stands in this module because this module's tests already have that repository made; it
 * reads the publications of all three modules, and the marker of the Gradle plugin.
 */
class PublishedPomsTest
{

	static final String VERSION = System.getProperty("pluginVersion");
	static final Path REPOSITORY = Path.of(System.getProperty("functionalTestRepository"));
	static final String PROJECT = "https://github.com/astrapi69/mutation-ratchet";

	@ParameterizedTest(name = "{0}:{1}")
	@CsvSource({ "io.github.astrapi69, mutation-ratchet-core, mutation-ratchet-core",
			"io.github.astrapi69, mutation-ratchet-maven-plugin, mutation-ratchet-maven-plugin",
			"io.github.astrapi69, mutation-ratchet-gradle-plugin, mutation-ratchet-gradle-plugin",
			"io.github.astrapi69.mutation-ratchet, io.github.astrapi69.mutation-ratchet.gradle.plugin, mutation-ratchet" })
	void thePomCarriesWhatMavenCentralAsksOfIt(String group, String artifact, String name)
		throws Exception
	{
		Document pom;
		try (InputStream in = Files.newInputStream(newest(directory(group, artifact), ".pom")))
		{
			pom = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(in);
		}

		assertEquals(group, text(pom, "/project/groupId"));
		assertEquals(artifact, text(pom, "/project/artifactId"));
		assertEquals(VERSION, text(pom, "/project/version"));
		assertEquals(name, text(pom, "/project/name"));
		assertFalse(text(pom, "/project/description").isBlank(), "a description");
		assertEquals(PROJECT, text(pom, "/project/url"));
		assertEquals("MIT License", text(pom, "/project/licenses/license/name"));
		assertFalse(text(pom, "/project/licenses/license/url").isBlank(),
			"the place of the license");
		assertEquals("astrapi69", text(pom, "/project/developers/developer/id"));
		assertEquals("Asterios Raptis", text(pom, "/project/developers/developer/name"));
		assertEquals("scm:git:git@github.com:astrapi69/mutation-ratchet.git",
			text(pom, "/project/scm/connection"));
		assertEquals("scm:git:git@github.com:astrapi69/mutation-ratchet.git",
			text(pom, "/project/scm/developerConnection"));
		assertEquals(PROJECT, text(pom, "/project/scm/url"));
	}

	@ParameterizedTest(name = "{0}")
	@CsvSource({ "mutation-ratchet-core", "mutation-ratchet-maven-plugin",
			"mutation-ratchet-gradle-plugin" })
	void theSourcesAndTheJavadocArePublishedBesideTheJar(String artifact) throws IOException
	{
		Path directory = directory("io.github.astrapi69", artifact);
		String jar = newest(directory, ".pom").getFileName().toString().replaceFirst("\\.pom$", "");

		List<String> files;
		try (Stream<Path> all = Files.list(directory))
		{
			files = all.map(file -> file.getFileName().toString()).collect(Collectors.toList());
		}

		for (String file : List.of(jar + ".jar", jar + "-sources.jar", jar + "-javadoc.jar"))
		{
			assertTrue(files.contains(file), () -> "expected " + file + " among " + files);
		}
	}

	private static Path directory(String group, String artifact)
	{
		return REPOSITORY.resolve(group.replace('.', '/')).resolve(artifact).resolve(VERSION);
	}

	/**
	 * A file of a publication. A snapshot has the time of its publication in its name, so the last
	 * of the names is the newest.
	 */
	private static Path newest(Path directory, String extension) throws IOException
	{
		try (Stream<Path> files = Files.list(directory))
		{
			return files.filter(file -> file.getFileName().toString().endsWith(extension))
				.max(Comparator.comparing(file -> file.getFileName().toString())).orElseThrow();
		}
	}

	private static String text(Document document, String path) throws Exception
	{
		return XPathFactory.newInstance().newXPath().evaluate(path, document);
	}
}
