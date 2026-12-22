# Assignment 1: Prompt Design & Evaluation (written answers)

Skill Nexis, Generative AI & LLMs, Week 1. The notebook `Assignment_1_Prompt_Evaluation.ipynb` holds the code and the ten-example comparison.

## 1. Key concepts

**Tokens.** A token is the small unit of text a language model actually reads and writes. It can be a whole word, part of a word or a punctuation mark. In English a token is roughly three quarters of a word on average. Models, prices and limits are measured in tokens, not words, which is why a long word can use several tokens.

**Context window.** The context window is the maximum number of tokens a model can look at in one go, covering both the prompt and the answer it produces. It works like the model's working memory: anything outside it is invisible to the model. If the input is too long it must be cut, split into chunks or summarized. This is why my summarizer in Mini Project 1 splits long documents into chunks.

**Inference.** Inference means using an already trained model to produce an output. The parameters are fixed and nothing is learned. The model generates text one token at a time: it predicts probabilities for the next token, picks one, adds it to the context and repeats. Inference is cheap compared with training, which is the expensive step of adjusting the parameters.

**Hallucination.** A hallucination is output that sounds fluent and confident but is false or unsupported by the input. It happens because the model is trained to produce plausible next tokens, not to check facts, so it can fill gaps with invented details such as made-up names, numbers or sources. Ways to reduce and catch it: give the model the source text, ask it to use only that text, compare the output with the source, ask for citations, use retrieval (RAG) and check important claims independently.

## 2. Prompts for four tasks

| Task | Basic prompt | Improved prompt (what was added) |
|---|---|---|
| Summarization | "Summarize this." | "Summarize the text in one sentence of at most 20 words. Keep every number." (length limit, keep key facts) |
| Extraction | "Get the name." | "Extract the person's name from the text. Reply with only the name." (exact target, output format) |
| Classification | "Is this good or bad?" | "Classify the sentiment as exactly one word: positive, negative or neutral." (fixed label set, one-word output) |
| Question answering | "Who made it?" | "Answer the question using only the context. Reply with just the person's full name." (grounding in context, short answer format) |

The improved prompts follow the same pattern: a clear task, the allowed output (labels, length or format), a rule to use only the given text, and a labelled slot for the input and the answer.

## 3. Basic vs improved prompts on ten examples

Model: `google/flan-t5-base`. Ten cases: 3 question answering, 3 classification, 2 extraction, 2 summarization (see the notebook, section 2).

| # | Task | Expected | Basic output | Improved output |
|---|---|---|---|---|
| 1 | QA | 1889 | 1889 | 1889 |
| 2 | QA | Guido van Rossum | Guido van Rossum | Guido van Rossum |
| 3 | QA | Brazil | brazil | Brazil |
| 4 | Classification | negative | bad | negative |
| 5 | Classification | positive | happy | positive |
| 6 | Classification | neutral | The meeting is going to be a long one. | negative |
| 7 | Extraction | Priya Sharma | priya sharma | Priya Sharma |
| 8 | Extraction | 4821 | 4821 | 4821 |
| 9 | Summarization | solar panels cut electricity bills; cost recovered in about 6 years | Solar panels can save you money and cut your electricity bill. | Install solar panels. |
| 10 | Summarization | exercise improves sleep and mood; 30 minutes a day is enough | Exercise can improve your mood and sleep quality. | Exercise for at least 30 minutes a day. |

Basic prompt correct: 7 / 10. Improved prompt correct: 7 / 10.

## 4. Correctness and instruction-following errors

| Case | Prompt type | Error type | Details |
|---|---|---|---|
| 6 | Basic | Wrong answer | Returned "The meeting is going to be a long one." instead of a feeling |
| 6 | Improved | Wrong answer | Answered "negative" instead of neutral for a plain scheduling statement |
| 9 | Basic | Missing fact | Left out the payback time of about six years |
| 9 | Improved | Instruction not followed | Dropped the number and gave a command, not a summary |
| 10 | Basic | Missing fact | Left out the 30 minutes a day |
| 10 | Improved | Distorted fact | Said "at least 30 minutes", but the source says even 30 minutes is enough; lost the sleep and mood benefits |
| 4, 5 | Basic | Format | Used "bad" and "happy" instead of the labels negative and positive |
| 3, 7 | Basic | Format (minor) | Lowercase "brazil" and "priya sharma" |

**Summary of findings:** Improved prompts made the output format more reliable (exact labels and proper capitalisation), but overall correctness did not improve, with 7 of 10 correct in both versions. The neutral-sentiment case failed in both versions. For summarization the improved prompt was worse: the 20-word limit produced "Install solar panels.", which dropped the key number and was a command instead of a summary. Stricter prompts help with format but can hurt content, so outputs still need checking.

## 5. Prompting vs RAG vs fine-tuning

### Prompting
- **What it is:** Giving the model clear instructions, examples and format rules in the prompt.
- **Does it change the model?** No.
- **Cost and effort:** Lowest, instant.
- **Best for:** Quick tasks, formatting, trying ideas.
- **Weakness:** Limited by the context window and the model's built-in knowledge.

### RAG (retrieval-augmented generation)
- **What it is:** Retrieving relevant text from your own documents and adding it to the prompt before the model answers.
- **Does it change the model?** No.
- **Cost and effort:** Medium: needs a document store and a retrieval step.
- **Best for:** Up-to-date or private knowledge, and reducing hallucination by grounding answers in sources.
- **Weakness:** Answer quality depends on retrieving the right chunks.

### Fine-tuning
- **What it is:** Training the model further on your own examples so its behaviour or style changes.
- **Does it change the model?** Yes (the parameters are updated).
- **Cost and effort:** Highest: needs data, compute and evaluation.
- **Best for:** Consistent tone or format, specialised tasks, and behaviour that prompting cannot achieve.
- **Weakness:** Costly, can be hard to update, and may forget or overfit.

A sensible order is to start with prompting, add RAG when the model needs knowledge it does not have, and fine-tune only when the first two are not enough.
