from app.rag.retrieve import retrieve

GROUPS = {
    "dentro del corpus (inglés)": [
        "how do I keep state in a component",
        "how to write stories with args",
        "what is the difference between useState and useReducer",
        "how do I share state between components",
        "how do I configure Storybook decorators",
    ],
    "fuera del corpus": [
        "best pizza recipe",
        "what is the capital of France",
        "how do I train a neural network in PyTorch",
        "how do I deploy a React app to Vercel",
        "explain Vue's composition API",
    ],
    "dentro del corpus (español)": [
        "cómo mantengo el estado en un componente",
        "cómo escribo stories con args en Storybook",
        "cuál es la diferencia entre useState y useReducer",
    ],
}

if __name__ == "__main__":
    for label, questions in GROUPS.items():
        print(f"\n== {label} ==")
        for q in questions:
            hit = retrieve(q, k=1)[0]
            print(f"{hit.distance:.3f}  {q}\n       {hit.url}")