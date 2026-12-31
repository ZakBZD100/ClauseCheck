import { useRef, useState } from 'react'
import EXEMPLE from './exemple.js'

const FAMILLE = {
  reconduction_tacite: 'Reconduction tacite',
  penalites: 'Pénalités',
  limitation_responsabilite: 'Limitation de responsabilité',
  autre: 'Autre',
}

const RISQUE = { eleve: 'Risque élevé', moyen: 'Risque moyen', faible: 'Risque faible' }

export default function App() {
  const [onglet, setOnglet] = useState('fichier')
  const [fichier, setFichier] = useState(null)
  const [texte, setTexte] = useState('')
  const [survol, setSurvol] = useState(false)
  const [charge, setCharge] = useState(false)
  const [erreur, setErreur] = useState('')
  const [res, setRes] = useState(null)
  const [sel, setSel] = useState(null)
  const [filtre, setFiltre] = useState('tous')
  const input = useRef(null)

  function prendre(f) {
    if (!f) return
    setFichier(f)
    setErreur('')
  }

  function reset() {
    setRes(null)
    setSel(null)
    setFichier(null)
    setTexte('')
    setErreur('')
    setFiltre('tous')
    if (input.current) input.current.value = ''
  }

  async function lancer() {
    setErreur('')
    let rep
    setCharge(true)
    try {
      if (onglet === 'fichier') {
        if (!fichier) { setErreur('Aucun fichier sélectionné.'); setCharge(false); return }
        const fd = new FormData()
        fd.append('fichier', fichier)
        rep = await fetch('/analyze/fichier', { method: 'POST', body: fd })
      } else {
        if (!texte.trim()) { setErreur('Le texte est vide.'); setCharge(false); return }
        rep = await fetch('/analyze', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ texte }),
        })
      }
      const data = await rep.json().catch(() => null)
      if (!rep.ok) {
        setErreur((data && data.detail) ? String(data.detail) : ('Erreur serveur (' + rep.status + ')'))
        setCharge(false)
        return
      }
      setRes(data)
      const premier = data.clauses.find((c) => c.risque === 'eleve') || data.clauses[0]
      setSel(premier ? premier.id : null)
      setFiltre('tous')
    } catch (e) {
      setErreur('Le serveur ne répond pas.')
    }
    setCharge(false)
  }

  const clauses = res ? res.clauses.filter((c) => filtre === 'tous' || c.risque === filtre) : []
  const courante = res ? res.clauses.find((c) => c.id === sel) : null

  return (
    <div className="page">
      <header className="tete">
        <div>
          <h1>ClauseCheck <span>FR</span></h1>
          <p className="sous">Repérage des clauses à risque dans un contrat, avec l'article de loi correspondant.</p>
        </div>
        {res && (
          <div className="compteurs">
            <div><b>{res.nb_clauses}</b><small>clauses</small></div>
            <div><b>{res.nb_alertes}</b><small>alertes</small></div>
            <button className="lien" onClick={reset}>Nouveau contrat</button>
          </div>
        )}
      </header>

      <div className="bandeau" role="note">{res ? res.avertissement : "Outil d'aide à la lecture. Il ne remplace pas un avocat et ne constitue pas un avis juridique."}</div>

      {!res && (
        <section className="depot">
          <div className="onglets">
            <button className={onglet === 'fichier' ? 'on' : ''} onClick={() => setOnglet('fichier')}>Fichier PDF ou TXT</button>
            <button className={onglet === 'texte' ? 'on' : ''} onClick={() => setOnglet('texte')}>Coller le texte</button>
          </div>

          {onglet === 'fichier' ? (
            <label
              className={'zone' + (survol ? ' survol' : '') + (fichier ? ' plein' : '')}
              onDragOver={(e) => { e.preventDefault(); setSurvol(true) }}
              onDragLeave={() => setSurvol(false)}
              onDrop={(e) => { e.preventDefault(); setSurvol(false); prendre(e.dataTransfer.files[0]) }}
            >
              <input ref={input} type="file" accept=".pdf,.txt" onChange={(e) => prendre(e.target.files[0])} />
              {fichier
                ? <><b>{fichier.name}</b><span>{(fichier.size / 1024).toFixed(0)} Ko — cliquer pour changer</span></>
                : <><b>Déposer le contrat ici</b><span>PDF ou TXT, 8 Mo maximum</span></>}
            </label>
          ) : (
            <>
              <textarea
                value={texte}
                onChange={(e) => setTexte(e.target.value)}
                placeholder="Coller ici le texte du contrat (les clauses séparées par une ligne vide)..."
                spellCheck={false}
              />
              <button className="lien" onClick={() => setTexte(EXEMPLE)}>Charger un exemple</button>
            </>
          )}

          {erreur && <p className="erreur">{erreur}</p>}
          <button className="principal" disabled={charge} onClick={lancer}>
            {charge ? 'Analyse en cours…' : 'Analyser le contrat'}
          </button>
        </section>
      )}

      {res && (
        <section className="resultat">
          <div className="colonne">
            <div className="filtres">
              {[['tous', 'Toutes'], ['eleve', 'Élevé'], ['moyen', 'Moyen']].map(([k, lab]) => (
                <button key={k} className={filtre === k ? 'on' : ''} onClick={() => setFiltre(k)}>
                  {lab} <span>{k === 'tous' ? res.clauses.length : res.clauses.filter((c) => c.risque === k).length}</span>
                </button>
              ))}
            </div>
            <div className="contrat">
              {clauses.map((c) => (
                <article
                  key={c.id}
                  className={'bloc ' + c.risque + (sel === c.id ? ' choisi' : '')}
                  onClick={() => setSel(c.id)}
                >
                  <div className="entete">
                    <h3>{c.titre}</h3>
                    <span className={'etiquette ' + c.risque}>{RISQUE[c.risque] || c.risque}</span>
                  </div>
                  <p className="corps">{c.texte.startsWith(c.titre) ? c.texte.slice(c.titre.length).trim() : c.texte}</p>
                  <div className="pied">{(FAMILLE[c.famille] || c.famille)} · confiance {Math.round((c.confiance || 0) * 100)} %</div>
                </article>
              ))}
              {clauses.length === 0 && <p className="vide">Aucune clause pour ce filtre.</p>}
            </div>
          </div>

          <aside className="detail">
            {!courante && <p className="vide">Cliquer une clause pour voir l'explication.</p>}
            {courante && (
              <>
                <div className="detail-tete">
                  <h2>{courante.titre}</h2>
                  <span className={'etiquette ' + courante.risque}>{RISQUE[courante.risque]}</span>
                </div>
                <p className="famille">{FAMILLE[courante.famille] || courante.famille}</p>

                <div className="jauge" title="Confiance du classifieur">
                  <i style={{ width: Math.round((courante.confiance || 0) * 100) + '%' }}></i>
                </div>

                <h4>Ce que ça veut dire</h4>
                <p className="explication">{courante.explication}</p>

                <h4>Articles de référence</h4>
                {courante.articles && courante.articles.length > 0 ? (
                  <ul className="articles">
                    {courante.articles.map((a, i) => (
                      <li key={i}>
                        <a href={a.url} target="_blank" rel="noreferrer">{a.code} art. {a.numero}</a>
                      </li>
                    ))}
                  </ul>
                ) : <p className="muet">Aucun article associé.</p>}

                {!courante.source_verifiee && (
                  <p className="non-source">Citation non vérifiée dans l'index : à contrôler.</p>
                )}

                <h4>Questions à poser</h4>
                {courante.questions && courante.questions.length > 0 ? (
                  <ul className="questions">
                    {courante.questions.map((q, i) => <li key={i}>{q}</li>)}
                  </ul>
                ) : <p className="muet">Aucune question suggérée.</p>}
              </>
            )}
          </aside>
        </section>
      )}

      <footer className="pied-page">
        Aucun contrat n'est enregistré : le texte est analysé en mémoire puis oublié.
      </footer>
    </div>
  )
}
