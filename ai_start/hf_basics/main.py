from transformers import pipeline

pipe = pipeline("image-text-to-text", model="HuggingFaceTB/SmolVLM-500M-Instruct")

messages = [
    {
        "role": "user",
        "content": [
            {
                "type": "image",
                "url": "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/p-blog/candy.JPG",
            },
            {"type": "text", "text": "What animal is on the candy?"},
        ],
    },
]

print("Model loaded! Generating answer...")
result = pipe(text=messages, max_new_tokens=50)  # type: ignore
print(result[0]["generated_text"][-1]["content"])