# RAGnaGrok

## RAG(doll) App (OpenShift Docs Q&A)

This app provides Retrieval-Augmented Generation over selected OpenShift docs.
It ingests AsciiDoc/Markdown files, embeds them, stores in a vector DB (Chroma),
and exposes a Django REST endpoint `/rag/query`.

### Setup

```bash
# install dependencies
pip install -r requirements.txt

# migrate DB
python manage.py migrate

# ingest OpenShift docs (after cloning openshift-docs repo)
python manage.py ingest_docs --path ../openshift-docs

# run server
./run.sh
```

## Agent App (Incident Mitigation Assistant)

This app simulates an SRE assistant. It stores incidents, logs, and tickets in a Django ORM database.
An "agent" can read incidents, fetch logs, consult the RAG app for docs, and take actions
(create tickets, notify Slack).

### Setup
```bash
pip install -r requirements.txt

# migrate DB
python manage.py migrate

# seed incidents
python manage.py seed_incidents

# run server
./run.sh
```