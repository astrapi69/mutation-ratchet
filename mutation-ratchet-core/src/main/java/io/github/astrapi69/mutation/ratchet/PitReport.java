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

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.SortedMap;
import java.util.TreeMap;

import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.parsers.ParserConfigurationException;

import org.w3c.dom.Element;
import org.w3c.dom.Node;
import org.xml.sax.ErrorHandler;
import org.xml.sax.SAXException;
import org.xml.sax.SAXParseException;

/**
 * The mutants of a report of PIT, the file {@code mutations.xml}, each as the line a baseline file
 * holds for it: {@code class | method | mutator without its package | description}.
 * <p>
 * A mutant is a {@code mutation} element directly under the root, and it is a detected one when its
 * attribute {@code detected} is {@code true}. A field of the line is the text of the first child
 * element of that name, up to the first element inside it, with every run of white space as one
 * space. This is how the script reads the report, and the tests hold the two against each other.
 */
final class PitReport
{

	/** The feature of the JDK's parser that refuses a document type declaration. */
	private static final String NO_DOCUMENT_TYPE = "http://apache.org/xml/features/disallow-doctype-decl";

	/** Every problem the parser names ends the reading, and none is printed by the parser. */
	private static final ErrorHandler STRICT = new ErrorHandler()
	{
		@Override
		public void warning(SAXParseException exception)
		{
		}

		@Override
		public void error(SAXParseException exception) throws SAXException
		{
			throw exception;
		}

		@Override
		public void fatalError(SAXParseException exception) throws SAXException
		{
			throw exception;
		}
	};

	private final Map<String, Integer> every = new HashMap<>();

	private final SortedMap<String, Integer> detected = new TreeMap<>(PythonText.BY_CODE_POINT);

	private int total;

	private int found;

	private PitReport()
	{
	}

	/**
	 * Reads the report. It is not an error here that a report holds no mutant; {@link #total()}
	 * says so.
	 */
	static PitReport read(Path path) throws IOException, SAXException, ParserConfigurationException
	{
		PitReport report = new PitReport();
		for (Node child = root(path).getFirstChild(); child != null; child = child.getNextSibling())
		{
			if (named(child, "mutation"))
			{
				report.add((Element)child);
			}
		}
		return report;
	}

	/** How many mutants the report holds. */
	int total()
	{
		return total;
	}

	/** How many of them are detected. */
	int found()
	{
		return found;
	}

	/** How often the report holds the mutant of this line, detected or not. */
	int every(String line)
	{
		return every.getOrDefault(line, 0);
	}

	/** How often the report holds the mutant of this line as a detected one. */
	int detected(String line)
	{
		return detected.getOrDefault(line, 0);
	}

	/** The lines of the detected mutants in the order of the file, each with its number. */
	SortedMap<String, Integer> detected()
	{
		return detected;
	}

	private void add(Element mutation)
	{
		String line = line(mutation);
		every.merge(line, 1, Integer::sum);
		total++;
		if ("true".equals(mutation.getAttributeNS(null, "detected")))
		{
			detected.merge(line, 1, Integer::sum);
			found++;
		}
	}

	/**
	 * The root of the document. The parser is the JDK's own, whatever else is on the class path of
	 * the build that runs this, and it reads nothing but the report: no document type declaration,
	 * so no entity of the document's own making, and no other file.
	 */
	private static Element root(Path path)
		throws IOException, SAXException, ParserConfigurationException
	{
		DocumentBuilderFactory factory = DocumentBuilderFactory.newDefaultInstance();
		factory.setNamespaceAware(true);
		factory.setXIncludeAware(false);
		factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
		factory.setFeature(NO_DOCUMENT_TYPE, true);
		factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
		factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
		DocumentBuilder builder = factory.newDocumentBuilder();
		builder.setErrorHandler(STRICT);
		try (InputStream report = Files.newInputStream(path))
		{
			return builder.parse(report).getDocumentElement();
		}
	}

	/**
	 * The line of a mutant, without white space at its ends, as a line of the file is read: an
	 * empty first or last field would otherwise leave the space of the separator there, and the
	 * written line would not be the line that is read.
	 */
	private static String line(Element mutation)
	{
		String mutator = text(mutation, "mutator");
		return PythonText.strip(
			String.join(" | ", text(mutation, "mutatedClass"), text(mutation, "mutatedMethod"),
				mutator.substring(mutator.lastIndexOf('.') + 1), text(mutation, "description")));
	}

	private static String text(Element mutation, String name)
	{
		for (Node child = mutation.getFirstChild(); child != null; child = child.getNextSibling())
		{
			if (named(child, name))
			{
				return PythonText.words(textBeforeTheFirstElement(child));
			}
		}
		return "";
	}

	/** Comments and processing instructions do not end the text, an element does. */
	private static String textBeforeTheFirstElement(Node field)
	{
		StringBuilder text = new StringBuilder();
		for (Node child = field.getFirstChild(); child != null
			&& child.getNodeType() != Node.ELEMENT_NODE; child = child.getNextSibling())
		{
			if (child.getNodeType() == Node.TEXT_NODE
				|| child.getNodeType() == Node.CDATA_SECTION_NODE)
			{
				text.append(child.getNodeValue());
			}
		}
		return text.toString();
	}

	/** An element of this name in no namespace, which is how the script finds its elements. */
	private static boolean named(Node node, String name)
	{
		return node.getNodeType() == Node.ELEMENT_NODE && node.getNamespaceURI() == null
			&& name.equals(node.getLocalName());
	}
}
