import type { Checks } from "./types";

export const SITE = {
  name: "PLAGIX Plagiarism & AI Detector",
  shortName: "PLAGIX",
  url: (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/$/, ""),
  description:
    "Check text and documents for web plagiarism, AI-like writing patterns, duplicate content, grammar and citations, with clear explanations of what every score means.",
  contactEmail: process.env.NEXT_PUBLIC_CONTACT_EMAIL || "",
  // Static date for sitemap lastModified (avoids non-deterministic render-time dates).
  contentUpdated: "2026-12-09",
};

export const absoluteUrl = (path: string) => `${SITE.url}${path === "/" ? "" : path}`;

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
    title: "Plagiarism Checker — Compare Text Against Web Sources",
    h1: "Plagiarism Checker",
    navLabel: "Plagiarism Checker",
    description:
      "Check text for passages that match web sources. See matched words, source URLs and highlighted passages, and learn what the similarity score measures.",
    intro:
      "Search the web (Tavily) and academic records (OpenAlex) with distinctive sentences from your text, then compare your text passage by passage with every page and abstract found. Results list each matching source with its real URL or DOI, the matched words and the matching text side by side.",
    checks: { ...ALL, ai_detection: false, citations: false },
    sections: [
      {
        heading: "What the similarity score measures",
        body: [
          "The external similarity percentage is the provider's aggregated score: the share of your document's words that match any scanned source, combining identical text, minor changes and related meaning. A word that matches several sources is counted once.",
          "A high score is not proof of plagiarism. Properly quoted and cited material, common phrases and your own previously published work can all match legitimately. Review every highlighted passage in context.",
        ],
      },
      {
        heading: "What it does not cover",
        body: [
          "Coverage depends on what the provider can access. Paywalled journals, private repositories and content not indexed by the provider cannot be matched. Academic-database coverage is shown only when the provider subscription includes it.",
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
    title: "AI Content Detector — AI Writing Likelihood with Clear Limits",
    h1: "AI Content Detector",
    navLabel: "AI Content Detector",
    description:
      "Estimate whether text shows AI-like, human-like or mixed writing patterns, using the GPTZero API. Results show the provider's probabilities and confidence, not a verdict.",
    intro:
      "Our AI detector sends your text to GPTZero and shows exactly what the provider returns: its predicted class (human, AI or mixed), class probabilities and confidence level, with sentence highlights when available.",
    checks: { plagiarism: false, ai_detection: true, duplicate: false, grammar: false, citations: false },
    sections: [
      {
        heading: "How to read the result",
        body: [
          "We map the provider's predicted class to one of four plain-language categories: AI-like patterns detected, human-like patterns detected, mixed writing patterns, or inconclusive when no usable classification was returned.",
          "The probabilities are the provider's estimates. We do not adjust, re-weight or invent them.",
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
    title: "Duplicate Content Checker — Compare Texts and Find Repeats",
    h1: "Duplicate Content Checker",
    navLabel: "Duplicate Content",
    description:
      "Find repeated sentences inside a document and compare it with up to five texts you supply, with exact passage matching and near-duplicate detection. Runs locally.",
    intro:
      "This checker runs on our own servers and never contacts third parties. It finds sentences that repeat within your document, and, if you paste reference texts, the passages your document shares with them.",
    checks: { plagiarism: false, ai_detection: false, duplicate: true, grammar: false, citations: false },
    sections: [
      {
        heading: "How matching works",
        body: [
          "Exact matches are runs of at least eight consecutive words that appear in both texts, compared case- and punctuation-insensitively. Near-duplicates are sentences whose TF-IDF cosine similarity is 0.80 or higher, which catches light rewording.",
          "We also report winnowing fingerprint overlap and whole-document cosine similarity for each reference text, so you can see how closely the two texts relate overall.",
        ],
      },
      {
        heading: "Local, not internet-wide",
        body: [
          "This tool compares only the texts you provide. It is not an internet plagiarism check. Use the Plagiarism Checker for that.",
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
    title: "Essay Checker — Plagiarism, AI Patterns and Citations",
    h1: "Essay Checker",
    navLabel: "Essay Checker",
    description:
      "Review an essay before you submit it: web-source matches, AI-like writing patterns, repeated sentences and basic citation checks in one report.",
    intro:
      "Paste your essay or upload a DOCX or PDF to get one combined report: web-source similarity, an AI-writing estimate, internal repetition and a check that in-text citations match your reference list.",
    checks: ALL,
    sections: [
      {
        heading: "Before you submit",
        body: [
          "Use highlighted matches to confirm that every borrowed idea or quotation is cited. If a passage matches a source you used, add quotation marks or rewrite it in your own words with a citation.",
          "Citation checks look for in-text citations without a matching reference entry, and for references you never cited, in APA, MLA or Chicago author-date style.",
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
    title: "Research Paper Checker — Similarity and Reference Verification",
    h1: "Research Paper Checker",
    navLabel: "Research Paper Checker",
    description:
      "Check a research paper for web-source similarity and verify DOIs in its reference list against Crossref metadata.",
    intro:
      "Built for long-form academic writing: similarity against web sources, detection of DOIs with verification against Crossref records, and basic reference-list formatting checks.",
    checks: { ...ALL, ai_detection: false },
    sections: [
      {
        heading: "DOI verification",
        body: [
          "Each DOI found in your text is looked up in Crossref. We report whether it resolves and whether the registered authors and year appear in your reference entry, which catches typos and mismatched references.",
          "Crossref and other metadata services help verify references. They are not plagiarism databases.",
        ],
      },
      {
        heading: "Academic coverage",
        body: [
          "Similarity against subscription-only academic databases is available only where the plagiarism provider's plan includes it. The report states clearly when academic coverage was not part of the scan.",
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
    title: "PDF Plagiarism Checker — Upload a PDF and Check It",
    h1: "PDF Plagiarism Checker",
    navLabel: "PDF Checker",
    description:
      "Upload a PDF to extract its text and check it for web plagiarism, AI-like writing and duplicate content. Scanned PDFs are detected and flagged.",
    intro:
      "Upload a text-based PDF up to 10 MB. We extract its text in memory, never run embedded scripts, and show you the extracted text before anything is analysed.",
    checks: { ...ALL, citations: false },
    sections: [
      {
        heading: "Scanned PDFs",
        body: [
          "If a PDF contains images of pages rather than text, there is nothing to extract. We detect this and tell you. Text recognition (OCR) is not available yet, so run OCR yourself or upload the original document.",
        ],
      },
      {
        heading: "Security",
        body: [
          "Files are identified by their content, not their extension. Password-protected or damaged PDFs are rejected with a clear message, and the uploaded file itself is never stored.",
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
    title: "DOCX Plagiarism Checker — Check Word Documents",
    h1: "DOCX Plagiarism Checker",
    navLabel: "DOCX Checker",
    description:
      "Upload a Word (.docx) document to check it for web plagiarism and AI-like writing patterns. Macros are ignored and never executed.",
    intro:
      "Upload a .docx file up to 10 MB. We read only the document's text, ignore and report any macros, and never modify your file.",
    checks: { ...ALL, citations: false },
    sections: [
      {
        heading: "What gets extracted",
        body: [
          "The main body text, including line breaks and tabs. Headers, footers, comments and tracked-change history are not included. Legacy .doc files are not supported: save them as .docx or PDF first.",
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
    title: "Grammar Checker — Spelling, Grammar and Readability",
    h1: "Grammar Checker",
    navLabel: "Grammar Checker",
    description:
      "Check spelling and grammar with LanguageTool, plus local readability scores, long-sentence warnings and repeated-word detection.",
    intro:
      "Spelling and grammar suggestions come from LanguageTool when it is configured and you consent. Readability scores, long-sentence and repeated-word checks always run locally.",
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
    title: "Citation Checker — APA, MLA and Chicago Basics, DOI Lookup",
    h1: "Citation Checker",
    navLabel: "Citation Checker",
    description:
      "Find in-text citations without references, uncited references, and DOIs that do not resolve. Basic APA, MLA and Chicago author-date checks.",
    intro:
      "Paste a document with a References, Bibliography or Works Cited section. We detect the likely citation style, cross-check in-text citations against your entries, and verify DOIs with Crossref.",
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
    a: "Duplicate detection, reference comparison, readability and citation pattern checks run on PLAGIX servers. Only if you give consent for an analysis, sentence samples are sent to Tavily and OpenAlex (plagiarism search), and your text to GPTZero (AI detection) and, when configured, LanguageTool (grammar). DOIs, not your text, are sent to Crossref.",
  },
  {
    q: "Do you store my documents?",
    a: "No. Uploaded files are processed in memory and never saved. Extracted text and results are kept in server memory for up to one hour so you can view and download your report, and you can delete them sooner. Third-party providers handle data under their own terms.",
  },
  {
    q: "Is a high similarity score proof of plagiarism?",
    a: "No. Quotations, citations, common phrases and your own earlier work can match legitimately. A person should review the highlighted passages and their sources.",
  },
  {
    q: "How accurate is the AI detector?",
    a: "No AI detector is fully accurate. Results are probabilistic estimates from the provider, can be wrong in both directions, and are not proof of authorship.",
  },
  {
    q: "What happens if a provider is unavailable?",
    a: "You see that module marked as unavailable, failed or timed out, and the other results still appear. We never substitute an estimated or placeholder score.",
  },
  {
    q: "Which file formats can I upload?",
    a: "PDF (text-based), DOCX and plain-text files up to 10 MB. Scanned PDFs are detected, but text recognition (OCR) is not available yet.",
  },
];
