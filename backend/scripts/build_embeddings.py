"""Pré-calcula embeddings dos casos (Cohere multilingual via Bedrock): python -m backend.scripts.build_embeddings"""
import json
import os

from backend.app import bedrock, knowledge, pipeline

textos = [pipeline.texto_caso(c) for c in knowledge.CASOS_SEED]
vecs = bedrock.embed(textos, "search_document")
out = {c["id"]: [round(x, 5) for x in v] for c, v in zip(knowledge.CASOS_SEED, vecs)}
with open(os.path.join(knowledge.DATA, "embeddings.json"), "w") as f:
    json.dump(out, f)
print(len(out), "embeddings")
