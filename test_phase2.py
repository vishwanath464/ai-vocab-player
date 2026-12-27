from word_filter import WordFilter

wf = WordFilter(threshold=4.2)

sample_lines = [
    "I think his plan is completely absurd and reckless.",
    "We need to find a ubiquitous solution before midnight.",
    "She remained resilient despite the overwhelming odds.",
]

for line in sample_lines:
    print(f"Line: {line}")
    print(f"Hard words: {wf.find_hard_words(line)}\n")
    