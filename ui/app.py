"""Interface Streamlit pour analyser les avis et interroger le cours.

Lancer, API déjà démarrée dans un autre terminal : streamlit run ui/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # pour importer ui.client

import pandas as pd
import streamlit as st

from ui import client
from ui.analytics import distribution_confiance

st.set_page_config(page_title="Analyse de sentiment")
st.title("Analyse de sentiment des avis")

session = client.creer_session()
etat = client.sante(session)
if etat.ok:
    st.caption(f"API prête : {etat.message}")
else:
    st.error(etat.message)

onglet_avis, onglet_lot, onglet_cours = st.tabs(
    ["Un avis", "Un fichier d'avis", "Questions sur le cours"]
)

with onglet_avis:
    texte = st.text_area("Avis client")
    if st.button("Analyser"):
        reponse = client.predire(session, texte)
        if reponse.ok and reponse.label is not None and reponse.score is not None:
            st.metric(client.VERDICTS[reponse.label], f"{reponse.score:.0%}")
            if reponse.label == "INDETERMINE":
                st.info("La confiance est sous le seuil d'abstention : un humain doit trancher.")
        elif reponse.message == client.REFUS:
            st.warning(reponse.message)
        else:
            st.error(reponse.message)

with onglet_lot:
    fichier = st.file_uploader("Fichier CSV avec une colonne text", type="csv")
    if fichier is not None:
        try:
            avis = pd.read_csv(fichier)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
            st.error(f"Fichier CSV illisible : {exc}")
        else:
            if "text" not in avis.columns:
                st.error("Colonne text absente du fichier.")
            elif avis.empty:
                st.error("Le fichier CSV ne contient aucun avis.")
            else:
                reponses = client.predire_lot(session, avis["text"].fillna("").astype(str).tolist())
                avis["verdict"] = [
                    client.VERDICTS[r.label] if r.ok and r.label else r.message for r in reponses
                ]
                avis["confiance"] = [r.score for r in reponses]
                st.dataframe(avis, use_container_width=True)
                st.write(client.resumer(reponses))

                st.subheader("Répartition des verdicts")
                st.bar_chart(avis["verdict"].value_counts())

                st.subheader("Distribution de la confiance")
                st.bar_chart(distribution_confiance(avis["confiance"]))
                st.caption("Les avis dont le verdict est indéterminé (score strictement sous 0,60) sont à vérifier par un humain.")

                st.download_button(
                    "Télécharger les résultats", avis.to_csv(index=False),
                    file_name="resultats.csv", mime="text/csv"
                )


with onglet_cours:
    with st.form("questions_cours"):
        question = st.text_area(
            "Ta question sur le cours",
            placeholder="Quelle est la taille maximale d'un chunk dans le cours ?",
            max_chars=500,
        )
        question_posee = st.form_submit_button("Poser la question")

    if question_posee:
        with st.spinner("Recherche dans le cours…"):
            resultat = client.interroger_cours(session, question)
        if not resultat.ok:
            st.error(resultat.message)
        elif resultat.hors_corpus:
            st.info(resultat.message)
        else:
            st.markdown(resultat.message)
            st.subheader("Citations")
            for citation in resultat.citations:
                st.caption(" · ".join(partie for partie in (citation.source, citation.section) if partie))
                st.text(citation.extrait)
