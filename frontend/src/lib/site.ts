import type { Checks } from "./types";

export const SITE = {
  name: "PLAGIX Plagiarism & AI Detector",
  shortName: "PLAGIX",
  url: (process.env.NEXT_PUBLIC_SITE_URL || "https://plagix.sortstoolstack.in").replace(/\/$/, ""),
  description:
    "Compare text with your own references, find repeated passages, and review writing and citation patterns privately in your browser. No web search or AI verdict.",
  // Static date for sitemap lastModified (avoids non-deterministic render-time dates).
  contentUpdated: "2026-12-11",
};

export const absoluteUrl = (path: string) => {
  if (!path || path === "/") return `${SITE.url}/`;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  if (/\.[a-z0-9]+$/i.test(normalized)) return `${SITE.url}${normalized}`;
  return `${SITE.url}${normalized.endsWith("/") ? normalized : `${normalized}/`}`;
};

export const ECOSYSTEM_SITES = [
  { name: "SORTS ToolStack Hub", href: "https://sortstoolstack.in" },
  { name: "DevTools", href: "https://devtools.sortstoolstack.in" },
  { name: "IMVORA", href: "https://imvora.sortstoolstack.in" },
  { name: "PulseGrid", href: "https://pulsegrid.sortstoolstack.in" },
  { name: "PageOx", href: "https://pageox.sortstoolstack.in" },
  { name: "NUMIX", href: "https://numix.sortstoolstack.in" },
  { name: "Plagix", href: "https://plagix.sortstoolstack.in" },
  { name: "Logiqo", href: "https://logiqo.sortstoolstack.in" },
];

export const INSTAGRAM_URL = "https://www.instagram.com/sortstoolstack.in/";

export interface FaqItem {
  q: string;
  a: string;
}

export interface ToolPage {
  slug: string;
  title: string; // <title>
  h1: string;
  navLabel: string;
  description: string; // meta description
  intro: string;
  checks: Checks;
  sections: { heading: string; body: string[] }[];
  faq: FaqItem[];
}

const ALL: Checks = { plagiarism: true, ai_detection: true, duplicate: true, grammar: false, citations: true };

export const TOOL_PAGES: ToolPage[] = [
  {
    slug: "plagiarism-checker",
    title: "Plagiarism Checker: Local Text Comparison",
    h1: "Plagiarism Checker",
    navLabel: "Plagiarism Checker",
    description:
      "Compare your writing with references you provide using passage overlap, shingles and cosine similarity. Review highlighted matches privately in your browser.",
    intro:
      "Compare your text with passages you supply. The browser reports shared words, shingle containment, cosine similarity and highlighted sentence overlap; it does not search online sources.",
    checks: { ...ALL, ai_detection: false, citations: false },
    sections: [
      {
        heading: "What the similarity score measures",
        body: [
          "Local similarity uses five-word shingles, sentence-level token overlap and TF-IDF cosine similarity against the reference texts you enter. It does not represent a search of the web or academic databases.",
          "A high similarity score is not proof of plagiarism. Properly quoted and cited material, common phrases and your own earlier writing can match legitimately. Review passages in context.",
        ],
      },
      {
        heading: "What it does not cover",
        body: [
          "No external source collection is queried. Results are limited to the reference passages you add and cannot establish originality against material you did not provide.",
        ],
      },
    ],
    faq: [
      {
        q: "Why do I need to give consent before a plagiarism scan?",
        a: "Checking against the web requires sending a few sentences from your text to Tavily and OpenAlex. We only do that after you tick the consent box for that specific analysis.",
      },
      {
        q: "How long does a scan take?",
        a: "Usually under a few minutes. Long documents can take longer. Results appear on the page as soon as the provider delivers them.",
      },
    ],
  },
  {
    slug: "ai-content-detector",
    title: "AI Content Checker: Clear Limits, No Verdict",
    h1: "AI Content Detector",
    navLabel: "AI Content Detector",
    description:
      "Review writing patterns without an AI probability or authorship verdict. Analysis runs in your browser and explains why automated detectors can be wrong.",
    intro:
      "This page does not run an AI-authorship model. It explains the limits of automated detection and offers local writing signals without claiming to identify who wrote text.",
    checks: { plagiarism: false, ai_detection: true, duplicate: false, grammar: false, citations: false },
    sections: [
      {
        heading: "How to read the result",
        body: [
          "PLAGIX does not provide an AI-generated probability or classify text as human or AI. Local style signals cannot reliably establish authorship.",
          "Do not use writing patterns as evidence for academic, employment or disciplinary decisions.",
        ],
      },
      {
        heading: "Limitations you should know",
        body: [
          "No AI detector is 100% accurate. Human writing, especially short, formulaic or non-native English text, can be flagged as AI-like, and edited AI text can pass as human.",
          "An AI-likelihood estimate is not proof of authorship and should never be the sole basis for an academic or disciplinary decision.",
        ],
      },
    ],
    faq: [
      {
        q: "Is the AI detection result proof that someone used AI?",
        a: "No. It is a statistical estimate of writing patterns. Treat it as one signal that calls for a conversation, not a conclusion.",
      },
      {
        q: "What languages are supported?",
        a: "GPTZero detects the language automatically and uses a multilingual model for non-English text. Reliability varies by language and length.",
      },
    ],
  },
  {
    slug: "duplicate-content-checker",
    title: "Duplicate Text Checker: Compare Local References",
    h1: "Duplicate Content Checker",
    navLabel: "Duplicate Content",
    description:
      "Find repeated sentences and compare your document with up to five references using local shingle overlap, cosine similarity and highlighted passages.",
    intro:
      "This checker runs in your browser. It finds repeated sentences and compares your document with up to five reference texts that you provide.",
    checks: { plagiarism: false, ai_detection: false, duplicate: true, grammar: false, citations: false },
    sections: [
      {
        heading: "How matching works",
        body: [
          "The tool compares word shingles and sentence token overlap, with TF-IDF cosine similarity as a second view. Similarity thresholds are heuristic and can miss paraphrases or flag common wording.",
          "Highlighted passages show shared or strongly overlapping sentences. Treat matches as prompts for review, not conclusions about intent.",
        ],
      },
      {
        heading: "Local, not internet-wide",
        body: [
          "This tool compares only the current document and text references you provide. It is not an internet plagiarism check.",
        ],
      },
    ],
    faq: [
      {
        q: "Is my text sent to anyone?",
        a: "No. Duplicate and reference comparisons run entirely on PLAGIX servers and are discarded when your analysis expires.",
      },
    ],
  },
  {
    slug: "essay-checker",
    title: "Essay Checker: Similarity, Writing and Citations",
    h1: "Essay Checker",
    navLabel: "Essay Checker",
    description:
      "Review essay similarity to supplied references, repeated passages, readability and citation patterns in one private browser-based report, with clear limits.",
    intro:
      "Paste an essay or read a DOCX locally to review reference similarity, repeated sentences, readability signals and basic citation patterns. No internet scan or AI verdict is run.",
    checks: ALL,
    sections: [
      {
        heading: "Before you submit",
        body: [
          "Review highlighted matches against your supplied references and confirm borrowed ideas and quotations have appropriate citations.",
          "Citation checks use common patterns to spot possible gaps. They do not prove that a reference exists or that formatting is correct.",
        ],
      },
    ],
    faq: [
      {
        q: "Will my essay be stored or added to a database?",
        a: "PLAGIX does not store your essay permanently: it is deleted when the analysis expires (within one hour) or when you delete it. Only short sentence samples are sent to the search providers, never the full essay.",
      },
    ],
  },
  {
    slug: "research-paper-checker",
    title: "Research Paper Checker: Local Reference Review",
    h1: "Research Paper Checker",
    navLabel: "Research Paper Checker",
    description:
      "Review a paper against references you provide and inspect citation patterns locally. DOI strings may be detected, but are not resolved or verified.",
    intro:
      "Use local comparison and citation-pattern indicators to review a research paper. The tool does not search academic databases or resolve DOI metadata.",
    checks: { ...ALL, ai_detection: false },
    sections: [
      {
        heading: "DOI verification",
        body: [
          "DOI strings can be detected in your text, but no Crossref request is made and no DOI existence or metadata verification is provided.",
          "Confirm reference details with a trusted catalog or publisher record.",
        ],
      },
      {
        heading: "Academic coverage",
        body: [
          "The tool compares only the supplied texts. It does not access subscription journals, repositories or academic databases.",
        ],
      },
    ],
    faq: [
      {
        q: "Does a verified DOI mean my citation is correctly formatted?",
        a: "No. It means the DOI exists and the metadata is consistent with your entry. Formatting checks are basic pattern checks, not a full style-guide validation.",
      },
    ],
  },
  {
    slug: "pdf-plagiarism-checker",
    title: "PDF Text Checker: Paste Extracted Text Privately",
    h1: "PDF Plagiarism Checker",
    navLabel: "PDF Checker",
    description:
      "PDF upload is not available in local mode. Copy text from a PDF into the analyzer to compare it with supplied references and review local writing signals.",
    intro:
      "PDF decoding is not included in this browser-only build. Copy selectable text from your PDF and paste it into the analyzer; no PDF file is uploaded.",
    checks: { ...ALL, citations: false },
    sections: [
      {
        heading: "Scanned PDFs",
        body: [
          "Scanned PDF pages are images and need OCR before they can be checked. Run OCR on your device, then paste the extracted text.",
        ],
      },
      {
        heading: "Security",
        body: [
          "The app does not open or upload PDFs. Use your PDF viewer to copy text, then review the extracted text before analysis.",
        ],
      },
    ],
    faq: [
      {
        q: "Why is my PDF's text in a strange order?",
        a: "PDFs store text by position on the page, so multi-column layouts can extract out of order. You can correct the text in the editor before analysing.",
      },
    ],
  },
  {
    slug: "docx-plagiarism-checker",
    title: "DOCX Text Checker: Private Browser Analysis",
    h1: "DOCX Plagiarism Checker",
    navLabel: "DOCX Checker",
    description:
      "Read DOCX text locally in your browser, then compare with supplied references and review writing signals privately without uploading the document.",
    intro:
      "Choose a .docx file up to 10 MB. Its document body XML is read in this browser; the file is not sent to a server and macros are not executed.",
    checks: { ...ALL, citations: false },
    sections: [
      {
        heading: "What gets extracted",
        body: [
          "The reader extracts paragraphs and text runs from the main body. Headers, footers, comments and tracked-change interpretation may be omitted. Legacy .doc is unsupported.",
        ],
      },
    ],
    faq: [
      {
        q: "My document contains macros. Is that a problem?",
        a: "No. Macros are never run. We read the document as data and tell you that macros were present and ignored.",
      },
    ],
  },
  {
    slug: "grammar-checker",
    title: "Writing Checker: Grammar Signals and Readability",
    h1: "Grammar Checker",
    navLabel: "Grammar Checker",
    description:
      "Review approximate readability, long sentences, repeated words, passive constructions and quotation hygiene using local heuristics in your browser.",
    intro:
      "Writing checks run locally and flag repeated words, possible passive voice, long sentences, quote balance and readability estimates. They are not full proofreading.",
    checks: { plagiarism: false, ai_detection: false, duplicate: false, grammar: true, citations: false },
    sections: [
      {
        heading: "Readability scores",
        body: [
          "Flesch reading ease and Flesch–Kincaid grade are classic formulas based on sentence length and syllables per word. They are approximate and designed for English. Treat them as guides, not targets.",
        ],
      },
    ],
    faq: [
      {
        q: "Why are no spelling errors shown?",
        a: "Spelling and grammar checks need LanguageTool and your consent to send text to it. Without both, only the local checks run, and the results say so.",
      },
    ],
  },
  {
    slug: "citation-checker",
    title: "Citation Checker: Local Reference Pattern Review",
    h1: "Citation Checker",
    navLabel: "Citation Checker",
    description:
      "Inspect citation patterns, reference headings and DOI strings locally. No DOI lookup is performed; results are heuristic and need manual verification.",
    intro:
      "Paste a document with a References, Bibliography or Works Cited section. The browser checks basic citation patterns and possible missing references without contacting Crossref.",
    checks: { plagiarism: false, ai_detection: false, duplicate: false, grammar: false, citations: true },
    sections: [
      {
        heading: "What is checked",
        body: [
          "In-text citations like (Smith, 2020), Smith (2020), (Smith 23) or (Smith 2020, 23); a reference section heading; whether each entry matches the basic pattern of the detected style; and whether cited authors appear in your references and vice versa.",
          "These are pattern checks and cannot confirm that every element of a citation is correct. Always check against your style guide.",
        ],
      },
    ],
    faq: [
      {
        q: "Which citation styles are supported?",
        a: "Basic patterns for APA (7th), MLA (9th) and Chicago author-date. Numeric styles such as IEEE and Vancouver are not yet analysed.",
      },
    ],
  },
];

const LOCAL_FAQ: Record<string, FaqItem[]> = {
  "plagiarism-checker": [
    { q: "Does this search the public web?", a: "No. Browser-only mode compares your text with reference passages you add. It does not search the web or academic databases." },
    { q: "How is similarity calculated?", a: "Five-word shingles, sentence overlap and TF-IDF cosine similarity provide complementary comparisons. Short inputs use smaller shingles." },
    { q: "Does a match prove plagiarism?", a: "No. Similar wording can be quoted, common, or independently written. Review every highlighted passage and cite sources appropriately." },
    { q: "Is my text uploaded?", a: "No. Local mode keeps analysis in this browser. An operator-configured remote API is optional and may process text under its own policy." },
  ],
  "ai-content-detector": [
    { q: "Can this prove text was written by AI?", a: "No. The local browser mode does not run an AI-authorship model or provide an AI probability." },
    { q: "What does the AI patterns check do?", a: "It displays an explicit no-verdict notice rather than inferring authorship from unreliable writing patterns." },
    { q: "Is the text sent to an AI service?", a: "Not in local mode. Text is analyzed in your browser and is not sent to an AI detection provider." },
    { q: "Can I rely on AI detection for discipline?", a: "No. Automated writing estimates can be wrong and should never be the sole basis for academic or employment decisions." },
  ],
  "duplicate-content-checker": [
    { q: "What is compared?", a: "The checker finds repeated or strongly overlapping sentences in your document and compares it with up to five references you provide." },
    { q: "Does it search the internet?", a: "No. It compares only the current document and reference texts entered by you." },
    { q: "How are near-duplicates identified?", a: "Sentence token overlap and five-word shingles identify exact and similar passages. These are heuristic signals, not a judgment of intent." },
    { q: "Is my document stored?", a: "No. In local browser mode the text remains in the current page and is not uploaded or saved by PLAGIX." },
  ],
  "essay-checker": [
    { q: "What checks are included?", a: "The report combines local reference comparison, repeated-sentence detection, writing-quality heuristics and citation-pattern checks." },
    { q: "Does it search online sources?", a: "No. Browser-only analysis compares only with references that you provide; it does not search the web." },
    { q: "Does it determine AI authorship?", a: "No. It does not make an AI-authorship determination or assign a probability." },
    { q: "Is my essay uploaded or retained?", a: "No. Local mode processes text in your browser. Avoid enabling a remote API unless you have reviewed its operator privacy policy." },
  ],
  "research-paper-checker": [
    { q: "Does this search academic databases?", a: "No. Local mode checks only references you supply and does not query academic databases." },
    { q: "Are DOIs verified against Crossref?", a: "No. DOI strings can be identified locally, but resolution and metadata verification require an external service and are not performed." },
    { q: "What citation styles are supported?", a: "Basic citation and reference patterns are noted as heuristic checks; they do not replace a style guide or reference manager." },
    { q: "Is my research uploaded?", a: "No. The browser-only analyzer processes your text locally without sending it to a provider." },
  ],
  "pdf-plagiarism-checker": [
    { q: "Can I upload a PDF?", a: "PDF extraction is not available in this browser-only build. Copy text from the PDF and paste it into the analyzer." },
    { q: "Does the tool support scanned PDFs?", a: "No. Scanned PDFs require OCR, which is not included in this local browser mode." },
    { q: "What happens to my PDF?", a: "No PDF is uploaded. The app currently accepts local text formats and DOCX only." },
    { q: "How can I compare PDF text?", a: "Extract or copy the text on your device, paste it into the analyzer, and optionally add reference passages for comparison." },
  ],
  "docx-plagiarism-checker": [
    { q: "How is DOCX text extracted?", a: "The document body XML is read and parsed in your browser using a lightweight ZIP reader. The file is not uploaded." },
    { q: "Are macros executed?", a: "No. DOCX is treated as data; document macros and embedded scripts are not executed." },
    { q: "Which content is extracted?", a: "The current extractor reads body paragraphs and text runs. Headers, footers, comments and tracked-change interpretation may be omitted." },
    { q: "Can I use a legacy .doc file?", a: "No. Save the document as .docx or copy its text into the analyzer." },
  ],
  "grammar-checker": [
    { q: "Does this use LanguageTool?", a: "No. Local mode uses basic heuristics and readability formulas; it does not contact LanguageTool." },
    { q: "Which writing signals are checked?", a: "Repeated words, possible passive constructions, long sentences, quote balance and approximate readability are flagged." },
    { q: "Are results definitive grammar corrections?", a: "No. They are simple indicators that may miss errors or flag valid writing. Review suggestions in context." },
    { q: "Is my text sent to a service?", a: "No. Browser-only writing checks run locally and do not require a key or third-party account." },
  ],
  "citation-checker": [
    { q: "Does this verify citations with Crossref?", a: "No. It detects basic citation patterns and DOI strings locally but does not contact Crossref or verify DOI records." },
    { q: "What does the check look for?", a: "It detects a references heading, common author-year or numeric citation patterns, and likely uncited entries." },
    { q: "Which citation styles are supported?", a: "Basic APA-like, MLA-like and Chicago-like patterns may be recognized; this is not full style validation." },
    { q: "Can it confirm a source exists?", a: "No. A DOI or reference string is not independently verified. Check source metadata with a trusted catalog." },
  ],
};

for (const tool of TOOL_PAGES) {
  tool.faq = LOCAL_FAQ[tool.slug] ?? [];
}

export const INFO_PAGES = [
  { path: "/about", label: "About" },
  { path: "/faq", label: "FAQ" },
  { path: "/contact", label: "Contact" },
  { path: "/privacy", label: "Privacy Policy" },
  { path: "/terms", label: "Terms" },
  { path: "/disclaimer", label: "Disclaimer" },
];

export const PRIMARY_NAV = [
  { href: "/plagiarism-checker", label: "Plagiarism" },
  { href: "/ai-content-detector", label: "AI Detector" },
  { href: "/duplicate-content-checker", label: "Duplicates" },
  { href: "/citation-checker", label: "Citations" },
  { href: "/faq", label: "FAQ" },
];

export const GENERAL_FAQ: FaqItem[] = [
  {
    q: "Which services process my text?",
    a: "By default, supported file extraction, reference comparison, readability and citation pattern checks run in your browser. They do not contact external providers. A separately configured remote API may have different data practices.",
  },
  {
    q: "Do you store my documents?",
    a: "In browser-only mode, text and supported files are processed in the current page and are not uploaded or saved by PLAGIX. Browser memory is released when you leave or reset the page.",
  },
  {
    q: "Is a high similarity score proof of plagiarism?",
    a: "No. Quotations, citations, common phrases and your own earlier work can match legitimately. A person should review the highlighted passages and their sources.",
  },
  {
    q: "How accurate is the AI detector?",
    a: "Local mode does not run an AI-authorship detector or provide a probability. Writing patterns cannot reliably prove who wrote a text.",
  },
  {
    q: "What happens if a provider is unavailable?",
    a: "The default local report does not call external providers. If an operator configures a remote API, its availability and privacy practices are separate from local mode.",
  },
  {
    q: "Which file formats can I upload?",
    a: "TXT, Markdown, CSV, JSON, HTML and DOCX files up to 10 MB. PDF files are not decoded; copy their text from a local PDF viewer.",
  },
];

const PRACTICAL_GUIDANCE: Record<string, { heading: string; body: string[] }> = {
  "plagiarism-checker": {
    heading: "Best practices for reviewing reference overlap",
    body: [
      "When comparing a draft against your own source notes or earlier papers, inspect each highlighted passage in context rather than relying on the headline percentage. Direct quotations enclosed in quotation marks and accompanied by an accurate in-text citation are expected to match their source.",
      "If you spot unquoted phrasing that closely mirrors a reference, rewrite the idea in your own sentence structure and cite the original work. Keeping a clean separation between source notes and your draft prevents accidental patchwriting.",
    ],
  },
  "ai-content-detector": {
    heading: "Responsible use of writing-pattern signals",
    body: [
      "Automated writing-style metrics measure surface features such as sentence-length uniformity, lexical repetition, and structural predictability. Because careful academic prose, technical documentation, and non-native English writing often exhibit similar regularity, these signals frequently misclassify human-authored text.",
      "Use style feedback as a prompt to vary sentence rhythm, add concrete examples, and verify that every factual claim is backed by a primary source you have personally read.",
    ],
  },
  "duplicate-content-checker": {
    heading: "Reducing internal repetition across drafts",
    body: [
      "Repeated boilerplate, duplicated transitions, and recycled paragraphs weaken long-form articles and landing pages. Comparing sections side by side helps you spot where two chapters or web pages make the same point with nearly identical phrasing.",
      "Consolidate overlapping explanations into a single canonical section and link or refer back to it concisely. This improves reader clarity and keeps each page focused on a distinct topic.",
    ],
  },
  "essay-checker": {
    heading: "Pre-submission checklist for essays",
    body: [
      "Before submitting an academic essay, verify that every paraphrased argument is genuinely restated in your own words rather than lightly edited with synonym swaps. Check that all block quotes, statistics, and historical claims include page numbers or section references where required by your style guide.",
      "Read your introduction and conclusion together to confirm that your thesis statement aligns with the evidence presented in the body paragraphs.",
    ],
  },
  "research-paper-checker": {
    heading: "Maintaining integrity in multi-source manuscripts",
    body: [
      "Literature reviews and empirical manuscripts synthesize dozens of prior studies, making inadvertent phrasing overlap more likely. Compare your draft against the abstracts and key passages of the papers you cite to ensure your synthesis remains original.",
      "Double-check that your methods, results, and bibliography follow a consistent citation format—such as APA, MLA, Chicago, or IEEE—and that every in-text citation appears in your reference list.",
    ],
  },
  "pdf-plagiarism-checker": {
    heading: "Preparing text copied from PDF documents",
    body: [
      "PDFs often contain multi-column layouts, running headers, footers, and hyphenated line breaks that can distort sentence boundaries when copied. After pasting text from your local PDF viewer, skim for broken words or stray page numbers before running a comparison.",
      "Cleaning up line-break artifacts ensures accurate shingle matching and prevents false-negative misses on split sentences.",
    ],
  },
  "docx-plagiarism-checker": {
    heading: "Reviewing Word documents before sharing",
    body: [
      "DOCX files frequently accumulate tracked changes, comments, and pasted excerpts from collaborative drafts. Extracting the plain text locally lets you inspect the final prose without formatting distractions.",
      "Verify that any pasted reference material is clearly attributed and that your own commentary is distinct from quoted blocks before exporting or submitting the document.",
    ],
  },
  "grammar-checker": {
    heading: "Editing for clarity alongside originality",
    body: [
      "Clear, concise prose is easier to attribute accurately and less likely to rely on awkward, source-bound phrasing. Look for overly long sentences, passive constructions that obscure who performed an action, and repetitive transitional phrases.",
      "Pair readability checks with a careful read-aloud pass to catch missing words, agreement errors, and ambiguous pronoun references.",
    ],
  },
  "citation-checker": {
    heading: "Verifying citation completeness and consistency",
    body: [
      "Consistent citations protect your work from accidental misattribution and make it easy for readers to locate your sources. Confirm that every parenthetical or numbered reference in the body text corresponds to a complete entry in the bibliography.",
      "Check author spellings, publication years, DOIs, and URLs against the original publication, especially when converting between APA, MLA, Chicago, and Harvard styles.",
    ],
  },
};

for (const tool of TOOL_PAGES) {
  const extra = PRACTICAL_GUIDANCE[tool.slug];
  if (extra) {
    tool.sections.push(extra);
  }
}
