# Mini Project 1: AI Text Summarizer

Week 1 of the Skill Nexis Generative AI & LLMs internship.

Files in this part: `Mini_Project_1_Text_Summarizer.ipynb` (the notebook with outputs) and this file.

## What I built

A Python notebook that summarizes text using an existing model, `sshleifer/distilbart-cnn-12-6` from Hugging Face. I did not train anything.

- You give it some text and pick `short`, `medium` or `long`.
- If the text is empty, under 30 words, or the length is not one of the three, it returns an error message.
- If the text is too long for the model, it is split into chunks of about 600 words, each chunk is summarized, and the partial summaries are summarized again. Text over 4,000 words is cut off and the user is told.
- I added a step that trims each summary to its last full sentence, because two summaries were cut off in the middle of a sentence at first.

## The five examples

I used five short passages (photosynthesis, Chandrayaan-3, Python, the water cycle and sleep). The passages are in the notebook. I checked every summary against its source.

| Example | Length asked | Summary | Accurate? | What was wrong or missing | Words |
|---|---|---|---|---|---|
| 1. Photosynthesis | short | Photosynthesis is the process by which plants, algae and some bacteria turn light energy into chemical energy. Most life on Earth could not exist without photosynthesis. | Yes | Nothing false. It does not say how it works (chlorophyll, carbon dioxide and water making glucose, oxygen released). | 26 |
| 2. Chandrayaan-3 | medium | India's Chandrayaan-3 mission made a soft landing on the Moon in August 2023. The mission was run by the Indian Space Research Organisation, or ISRO. The landing module, called Vikram, carried a small rover named Pragyan. | Yes | Nothing false. It leaves out the south-pole landing and that India was the 4th country to land. | 36 |
| 3. Python | short | Python is widely used in web development, data analysis, automation and artificial intelligence. The name does not come from the snake but from the British comedy group Monty Python. | Yes | Nothing false. It leaves out the creator (Guido van Rossum) and the 1991 release. | 29 |
| 4. Water cycle | medium | The Sun heats water in oceans, lakes and rivers, and it evaporates into the air as water vapour. As the vapour rises it cools and condenses into tiny droplets, forming clouds. | Yes | Nothing false, but it stops after the clouds. Precipitation, runoff and groundwater are missing. | 31 |
| 5. Sleep | short | Health experts generally recommend that adults get between seven and nine hours of sleep each night. | Yes | Nothing false, but only the first sentence was kept. | 16 |

For the long-input test I used a 1,428-word text, which was split into 3 chunks. The final summary was well written but covered only the Python passage. It also said Python was "created in 1991", but the source says it was first released in 1991.

## What I found

None of the five summaries had a false fact. The main problem is missing detail, and the model mostly copies sentences from the source instead of rewriting them. The lengths matched what I asked for: 16 to 29 words for short and 31 to 36 words for medium.

## Model and prompts

I used the `sshleifer/distilbart-cnn-12-6` model from Hugging Face, an existing pre-trained summarization model, so no training was needed. I chose it because it is a smaller, faster version of BART that was already trained for summarization on news articles, and it runs on a free Colab session. This summarizer does not use a prompt template: the model is a summarization model that takes the text directly. Length is controlled with minimum and maximum token settings, so the user chooses short, medium or long, and each option maps to a different range of output tokens. The model can only read about 1,024 tokens at once, so long input is split into chunks of about 600 words, each chunk is summarized, and those partial summaries are summarized again into one final summary. Empty or very short input returns a clear error message instead of crashing, and input over 4,000 words is cut off with a notice to the user. One limitation I noticed is that the summaries often leave out important details, and when long input is split into chunks and summarized again, the final summary can cover only part of the text, so every summary has to be checked against the source. I also added a small step that trims each summary to its last complete sentence, because two summaries were cut off mid-sentence at first.
