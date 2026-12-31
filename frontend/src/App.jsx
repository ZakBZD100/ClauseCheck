import { useRef, useState } from 'react'
import EXEMPLE from './exemple.js'

const FAMILLE = {
  reconduction_tacite: 'Reconduction tacite',
  penalites: 'Pénalités',
  limitation_responsabilite: 'Limitation de responsabilité',
  autre: 'Autre',
}
const RISQUE = { eleve: 'Élevé', moyen: 'Moyen', faible: 'Faible' }

export default function App() {
  const [onglet, setOnglet] = useState('fichier')
  const [fichier, setFichier] = useState(null)
  const [texte, setTexte] = useState('')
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
    setRes(null); setSel(null); setFichier(null); setTexte('')
    setErreur(''); setFiltre('tous')
    if (input.current) input.current.value = ''
  }

  async function lancer() {
    setErreur('')
    let rep
    if (onglet === 'fichier' && !fichier) { setErreur('Aucun fichier.'); return }
    if (onglet === 'texte' && !texte.trim()) { setErreur('Texte vide.'); return }
    setCharge(true)
    try {
      if (onglet === 'fichier') {
        const fd = new FormData()
        fd.append('fichier', fichier)
        rep = await fetch('/analyze/fichier', { method: 'POST', body: fd })
      } else {
        rep = await fetch('/analyze', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ texte }),
        })
      }
      const data = await rep.json().catch(() => null)
      if (!rep.ok) {
        setErreur((data && data.detail) ? String(data.detail) : 'Erreur ' + rep.status)
        setCharge(false)
        return
      }
      setRes(data)
      const p = data.clauses.find((c) => c.risque === 'eleve') || data.clauses[0]
      setSel(p ? p.id : null)
      setFiltre('tous')
    } catch (e) {
      setErreur('Serveur injoignable.')
    }
    setCharge(false)
  }

  const clauses = res ? res.clauses.filter((c) => filtre === 'tous' || c.risque === filtre) : []
  const courante = res ? res.clauses.find((c) => c.id === sel) : null
  const compte = (k) => res.clauses.filter((c) => c.risque === k).length

  return (
    <div className="page">
      <header className="tete">
        <span className="marque">ClauseCheck</span>
        {res && <button className="lien" onClick={reset}>Nouveau contrat</button>}
      </header>
      <p className="avert">Outil d'aide à la lecture. Ne constitue pas un avis juridique.</p>

      {!res && (
        <section className="depot">
          <div className="onglets">
            <button className={onglet === 'fichier' ? 'on' : ''} onClick={() => setOnglet('fichier')}>Fichier</button>
            <button className={onglet === 'texte' ? 'on' : ''} onClick={() => setOnglet('texte')}>Texte</button>
          </div>

          {onglet === 'fichier' ? (
            <label
              className={'zone' + (fichier ? ' plein' : '')}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => { e.preventDefault(); prendre(e.dataTransfer.files[0]) }}
            >
              <input ref={input} type="file" accept=".pdf,.txt" onChange={(e) => prendre(e.target.files[0])} />
              {fichier
                ? <><b>{fichier.name}</b><span>{(fichier.size / 1024).toFixed(0)} Ko</span></>
                : <><b>Déposer un contrat</b><span>PDF ou TXT</span></>}
            </label>
          ) : (
            <>
              <textarea
                value={texte}
                onChange={(e) => setTexte(e.target.value)}
                placeholder="Texte du contrat"
                spellCheck={false}
              />
              <button className="lien" onClick={() => setTexte(EXEMPLE)}>Exemple</button>
            </>
          )}

          {erreur && <p className="erreur">{erreur}</p>}
          <button className="principal" disabled={charge} onClick={lancer}>
            {charge ? 'Analyse…' : 'Analyser'}
          </button>
        </section>
      )}

      {res && (
        <section className="resultat">
          <div className="colonne">
            <div className="filtres">
              {[['tous', 'Toutes', res.clauses.length], ['eleve', 'Élevé', compte('eleve')], ['moyen', 'Moyen', compte('moyen')]].map(([k, lab, n]) => (
                <button key={k} className={filtre === k ? 'on' : ''} onClick={() => setFiltre(k)}>
                  {lab} <span>{n}</span>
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
                  <div className="pied">{(FAMILLE[c.famille] || c.famille)} · {Math.round((c.confiance || 0) * 100)} %</div>
                </article>
              ))}
              {clauses.length === 0 && <p className="vide">Aucune clause.</p>}
            </div>
          </div>

          <aside className="detail">
            {!courante && <p className="vide">Sélectionner une clause.</p>}
            {courante && (
              <>
                <div className="detail-tete">
                  <h2>{courante.titre}</h2>
                  <span className={'etiquette ' + courante.risque}>{RISQUE[courante.risque]}</span>
                </div>
                <p className="famille">{FAMILLE[courante.famille] || courante.famille}</p>

                <label>Explication</label>
                <p>{courante.explication}</p>

                <label>Articles</label>
                {courante.articles && courante.articles.length > 0 ? (
                  <ul>
                    {courante.articles.map((a, i) => (
                      <li key={i}>
                        <a href={a.url} target="_blank" rel="noreferrer">{a.code} art. {a.numero}</a>
                      </li>
                    ))}
                  </ul>
                ) : <p className="muet">aucun</p>}

                {!courante.source_verifiee && <p className="non-source">Citation non vérifiée.</p>}

                {courante.questions && courante.questions.length > 0 && (
                  <>
                    <label>Questions</label>
                    <ul>
                      {courante.questions.map((q, i) => <li key={i}>{q}</li>)}
                    </ul>
                  </>
                )}
              </>
            )}
          </aside>
        </section>
      )}
    </div>
  )
}
