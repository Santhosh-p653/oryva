/**
 * Copy for the public pages. Facts come from the code and docs named in docs/seo.md; nothing here promises a
 * speed gain. The FAQ is rendered on the home page and reused, word for word, in its FAQPage JSON-LD.
 */

export interface UseCase {
  id: string;
  title: string;
  who: string;
  body: string;
}

export const USE_CASES: UseCase[] = [
  {
    id: "students",
    title: "Comprehension practice",
    who: "Students and exam aspirants",
    body: "Read a passage, then answer multiple-choice questions written from its text. You see which answers were right and what the passage said.",
  },
  {
    id: "professionals",
    title: "Speed with understanding",
    who: "Professionals",
    body: "See your reading speed next to your comprehension for the same passage, so a faster reading that missed the point shows up as one.",
  },
  {
    id: "researchers",
    title: "Measuring reading habits",
    who: "Researchers and curious readers",
    body: "Set a baseline per language, then compare later readings with it. Every session records its mode, active time and words per minute.",
  },
];

export interface Step {
  id: string;
  title: string;
  body: string;
}

export const STEPS: Step[] = [
  {
    id: "calibrate",
    title: "Calibrate",
    body: "Read three short passages at your normal pace and answer questions after each. The results become your baseline for that language.",
  },
  {
    id: "read",
    title: "Read",
    body: "Read a whole passage, or one word at a time at a pace you choose. The timer stops when you pause or switch tabs.",
  },
  {
    id: "quiz",
    title: "Quiz",
    body: "Answer four multiple-choice questions about the passage. Every answer is stated in the text.",
  },
  {
    id: "reflect",
    title: "Reflect",
    body: "Outline the passage, explain an idea with an analogy, or answer from memory. AI feedback is checked against the passage.",
  },
];

export interface Measure {
  id: string;
  name: string;
  body: string;
}

export const MEASURES: Measure[] = [
  {
    id: "wpm",
    name: "Words per minute (WPM)",
    body: "Words read divided by active reading time. In paragraph mode it assumes you read every word, so it is marked as an estimate.",
  },
  {
    id: "comprehension",
    name: "Comprehension",
    body: "The share of questions you answered correctly for that reading.",
  },
  {
    id: "effective",
    name: "Effective WPM",
    body: "WPM multiplied by comprehension. It is shown beside WPM and comprehension, never instead of them.",
  },
  {
    id: "baseline",
    name: "Change against your baseline",
    body: "Paragraph practice readings are compared with your calibrated baseline in the same language. Languages are never combined.",
  },
];

export interface AiService {
  id: string;
  name: string;
  use: string;
  sends: string;
}

/** From backend/app/ai/sarvam/context.md and backend/app/ai_features.py. Each runs only when you use the feature. */
export const AI_SERVICES: AiService[] = [
  {
    id: "sarvam-105b",
    name: "Sarvam-105B (Token Factory)",
    use: "Feedback on your outline, analogy and recall answers; drafts a passage's key ideas and practice questions.",
    sends: "The passage text and your written answer.",
  },
  {
    id: "prism",
    name: "Sarvam Prism",
    use: "Screens an answer before it is evaluated, and checks AI-drafted questions.",
    sends: "The passage text and your answer.",
  },
  {
    id: "dictate",
    name: "Sarvam Dictate",
    use: "Turns a spoken answer of up to 30 seconds into text you can correct.",
    sends: "The audio clip. It is passed on, not stored.",
  },
  {
    id: "bulbul",
    name: "Bulbul (text to speech)",
    use: "Reads a passage or your feedback aloud.",
    sends: "The passage or feedback text.",
  },
  {
    id: "saaras",
    name: "Saaras (speech to text)",
    use: "Transcribes an oral reading so ORYVA can count oral words per minute, a separate number.",
    sends: "Your recording. The temporary file is deleted after transcription.",
  },
  {
    id: "mayura",
    name: "Mayura (translation)",
    use: "Translates one sentence you select, or your feedback, into your support language.",
    sends: "The selected sentence or the feedback text.",
  },
];

export interface Faq {
  question: string;
  answer: string;
}

export const FAQ: Faq[] = [
  {
    question: "Will ORYVA make me read faster?",
    answer:
      "ORYVA does not promise a speed gain. It measures your speed and comprehension for each reading and compares them with your own baseline, so you can see what changes over time.",
  },
  {
    question: "What is Effective WPM?",
    answer:
      "Your words per minute multiplied by the share of questions you got right. ORYVA always shows it next to WPM and comprehension as a separate number.",
  },
  {
    question: "Which languages can I read in?",
    answer:
      "English and 10 Indian languages: Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia. Each language has its own baseline.",
  },
  {
    question: "Where do the passages come from?",
    answer:
      "The English and Tamil passages are public-domain texts from Internet Archive. Each passage lists its source and licence. The passage library shows the English ones.",
  },
  {
    question: "Is my reading sent to an AI service?",
    answer:
      "Timing, quizzes and scores never use AI. Text or audio goes to Sarvam AI only when you use an AI feature, such as feedback, voice answers, listening or translation.",
  },
  {
    question: "Do I need an account?",
    answer: "Yes, to save readings and baselines. The home page, passage library and privacy page are open to everyone.",
  },
];
