import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../../api";
import NotificationBell from "../../components/NotificationBell";

function PilotOrderDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [validating, setValidating] = useState(false);

  const [pendingFiles, setPendingFiles] = useState({ 1: null, 2: null });
  const [uploading, setUploading] = useState({ 1: false, 2: false });
  const [uploadError, setUploadError] = useState({ 1: "", 2: "" });

  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiResult, setAiResult] = useState(null);

  useEffect(() => {
    loadOrder();
  }, [id]);

  const loadOrder = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get(`/orders/pilot/${id}/`);
      setOrder(response.data);
      setNote(response.data.pilot_notes || "");
    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      if (err.response?.status === 404) {
        setError("Commande introuvable.");
      } else {
        setError("Impossible de charger la commande.");
      }
    } finally {
      setLoading(false);
    }
  };

  const validateOrder = async () => {
    try {
      setValidating(true);
      setError("");

      const response = await api.post(
        `/orders/pilot/${id}/review/`,
        {
          note: note,
        }
      );

      setOrder(response.data);
    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError(
        err.response?.data?.message ||
        "Impossible de valider la commande."
      );
    } finally {
      setValidating(false);
    }
  };

  const analyseWithAI = async () => {
    try {
      setAiLoading(true);
      setAiError("");

      const response = await api.post(`/orders/pilot/${id}/ai-analysis/`);
      setAiResult(response.data);
    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      if (err.response?.data?.similar_products) {
        setAiResult(err.response.data);
      } else {
        setAiResult(null);
      }

      setAiError(
        err.response?.data?.message ||
        "Impossible d'analyser cette commande avec l'IA."
      );
    } finally {
      setAiLoading(false);
    }
  };

  const classificationLabel = (value) => {
    switch (value) {
      case "EXISTING_LIKE":
        return "Produit existant similaire";
      case "NEW_VARIANT":
        return "Nouvelle variante";
      case "SIGNIFICANTLY_DIFFERENT":
        return "Significativement différent";
      default:
        return value || "—";
    }
  };

  const attentionLabel = (value) => {
    switch (value) {
      case "LOW":
        return "Faible";
      case "MEDIUM":
        return "Moyen";
      case "HIGH":
        return "Élevé";
      default:
        return value || "—";
    }
  };

  const logout = () => {
    localStorage.clear();
    navigate("/login");
  };

  const getStatusClass = (status) => {
    switch (status) {
      case "SUBMITTED":
        return "status submitted";

      case "READY_FOR_PRODUCTION":
        return "status ready";

      case "IN_PRODUCTION":
        return "status production";

      case "COMPLETED":
        return "status completed";

      case "CANCELLED":
        return "status cancelled";

      default:
        return "status";
    }
  };

  const handleFileSelect = (documentNumber, fileList) => {
    const file = fileList?.[0] || null;

    setPendingFiles((previous) => ({
      ...previous,
      [documentNumber]: file,
    }));

    setUploadError((previous) => ({
      ...previous,
      [documentNumber]: "",
    }));
  };

  const uploadDocument = async (documentNumber) => {
    const file = pendingFiles[documentNumber];

    if (!file) {
      setUploadError((previous) => ({
        ...previous,
        [documentNumber]: "Veuillez d'abord sélectionner un fichier PDF.",
      }));
      return;
    }

    const formData = new FormData();
    formData.append("document_number", documentNumber);
    formData.append("file", file);

    try {
      setUploading((previous) => ({ ...previous, [documentNumber]: true }));

      setUploadError((previous) => ({
        ...previous,
        [documentNumber]: "",
      }));

      await api.post(`/orders/pilot/${id}/documents/`, formData);

      setPendingFiles((previous) => ({
        ...previous,
        [documentNumber]: null,
      }));

      await loadOrder();
    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setUploadError((previous) => ({
        ...previous,
        [documentNumber]:
          err.response?.data?.message ||
          "Impossible de téléverser ce document.",
      }));
    } finally {
      setUploading((previous) => ({ ...previous, [documentNumber]: false }));
    }
  };

  if (loading) {
    return (
      <div className="dashboard-page">
        <div className="loading-container">
          <div className="spinner"></div>
          <p>Chargement de la commande...</p>
        </div>
      </div>
    );
  }

  if (error && !order) {
    return (
      <div className="dashboard-page">
        <header className="dashboard-header">
          <div>
            <h1>Elevator Order System</h1>
            <p>Espace Pilote</p>
          </div>

          <button onClick={logout}>
            Déconnexion
          </button>
        </header>

        <main className="dashboard-content">
          <div className="error-message">
            {error}
          </div>

          <button
            className="secondary-button"
            onClick={() => navigate("/pilot")}
          >
            ← Retour aux commandes
          </button>
        </main>
      </div>
    );
  }

  if (!order) {
    return null;
  }

  return (
    <div className="dashboard-page">

      <header className="dashboard-header">
        <div className="brand-section">
          <div className="brand-icon">E</div>

          <div>
            <h1>Elevator Order System</h1>
            <p>Espace Pilote</p>
          </div>
        </div>

        <div className="header-actions">
          <NotificationBell />
          <button
          className="logout-button"
          onClick={logout}
        >
          Déconnexion
        </button>
        </div>
      </header>

      <main className="dashboard-content">

        <button
          className="back-button"
          onClick={() => navigate("/pilot")}
        >
          ← Retour aux commandes
        </button>

        {/* TITLE */}
        <div className="detail-title">
          <div>
            <span className="order-number">
              Commande #{order.id}
            </span>

            <h2>{order.customer_name}</h2>

            <p>
              Créée le{" "}
              {new Date(order.created_at).toLocaleString("fr-FR")}
            </p>
          </div>

          <span className={getStatusClass(order.status)}>
            {order.status_label}
          </span>
        </div>

        {/* ERROR */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* GENERAL INFORMATION */}
        <section className="detail-card">

          <div className="card-header">
            <h3>Informations générales</h3>
          </div>

          <div className="info-grid">

            <div className="info-item">
              <span>Client</span>
              <strong>{order.customer_name}</strong>
            </div>

            <div className="info-item">
              <span>ID Client externe</span>
              <strong>
                {order.customer_external_id || "—"}
              </strong>
            </div>

            <div className="info-item reference-item">
              <span>Référence générée</span>
              <strong>{order.generated_reference}</strong>
            </div>

            <div className="info-item">
              <span>État de la référence</span>

              <strong
                className={
                  order.reference_status === "EXISTS"
                    ? "reference-exists"
                    : "reference-not-found"
                }
              >
                {order.reference_status_label}
              </strong>
            </div>

            <div className="info-item">
              <span>Vendeur</span>
              <strong>{order.seller_username}</strong>
            </div>

            <div className="info-item">
              <span>Dernière modification</span>
              <strong>
                {new Date(
                  order.updated_at
                ).toLocaleString("fr-FR")}
              </strong>
            </div>

          </div>

          <div className="ai-analysis-actions">
            <button
              type="button"
              className="secondary-button ai-analyse-button"
              onClick={analyseWithAI}
              disabled={aiLoading}
            >
              {aiLoading ? "Analyse en cours..." : "Analyser avec IA"}
            </button>
          </div>
        </section>

        {/* ANALYSE INTELLIGENTE */}
        {(aiLoading || aiError || aiResult) && (
          <section className="detail-card">
            <div className="card-header">
              <h3>Analyse intelligente</h3>
            </div>

            {aiLoading && (
              <div className="ai-loading">
                <div className="spinner"></div>
                <p>Comparaison des produits existants et analyse IA...</p>
              </div>
            )}

            {aiError && (
              <div className="error-message">
                {aiError}
              </div>
            )}

            {aiResult && !aiLoading && (
              <div className="ai-analysis-content">
                {aiResult.ai_analysis && (
                  <>
                    <div className="info-grid">
                      <div className="info-item">
                        <span>Classification</span>
                        <strong>
                          {classificationLabel(aiResult.ai_analysis.classification)}
                        </strong>
                      </div>

                      <div className="info-item">
                        <span>Niveau d'attention</span>
                        <strong>
                          {attentionLabel(aiResult.ai_analysis.attention_level)}
                        </strong>
                      </div>
                    </div>

                    <div className="ai-analysis-block">
                      <span>Résumé</span>
                      <p>{aiResult.ai_analysis.summary || "—"}</p>
                    </div>
                  </>
                )}

                <div className="ai-analysis-block">
                  <span>Produits similaires</span>

                  {aiResult.similar_products?.length > 0 ? (
                    <div className="ai-similar-list">
                      {aiResult.similar_products.map((product) => (
                        <div
                          className="ai-similar-item"
                          key={product.reference}
                        >
                          <strong>{product.reference}</strong>
                          <span>{product.similarity} %</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p>Aucun produit comparable n'a été trouvé.</p>
                  )}
                </div>

                {aiResult.ai_analysis && (
                  <>
                    <div className="ai-analysis-block">
                      <span>Différences principales</span>
                      {aiResult.ai_analysis.key_differences?.length > 0 ? (
                        <ul>
                          {aiResult.ai_analysis.key_differences.map((item) => (
                            <li key={item}>{item}</li>
                          ))}
                        </ul>
                      ) : (
                        <p>Aucune différence principale.</p>
                      )}
                    </div>

                    <div className="ai-analysis-block">
                      <span>Recommandation</span>
                      <p>{aiResult.ai_analysis.recommendation || "—"}</p>
                    </div>
                  </>
                )}
              </div>
            )}
          </section>
        )}

        {/* CONFIGURATION */}
        <section className="detail-card">

          <div className="card-header">
            <h3>Configuration du produit</h3>

            <span>
              {order.configurations?.length || 0} paramètres
            </span>
          </div>

          <div className="configuration-list">

            {order.configurations?.map((configuration) => (
              <div
                className="configuration-item"
                key={configuration.display_order}
              >
                <div className="configuration-number">
                  {configuration.display_order}
                </div>

                <div className="configuration-info">
                  <span>
                    {configuration.category_name}
                  </span>

                  <strong>
                    {configuration.option_label}
                  </strong>
                </div>

                <div className="configuration-code">
                  {configuration.option_code}
                </div>
              </div>
            ))}

          </div>
        </section>

        {/* DOCUMENTS */}
        <section className="detail-card">

          <div className="card-header">
            <h3>Documents</h3>

            <span>
              {order.documents?.length || 0} document(s)
            </span>
          </div>

          {order.documents?.length > 0 ? (

            <div className="documents-list">

              {order.documents.map((document) => (
                <div
                  className="document-item"
                  key={document.id}
                >
                  <div className="document-icon">
                    📄
                  </div>

                  <div className="document-info">
                    <strong>
                      Document {document.document_number}
                    </strong>

                    <span>
                      Ajouté par {document.uploaded_by}
                    </span>

                    <small>
                      {new Date(
                        document.uploaded_at
                      ).toLocaleString("fr-FR")}
                    </small>
                  </div>

                  <a
                    href={`http://127.0.0.1:8000${document.file}`}
                    target="_blank"
                    rel="noreferrer"
                    className="document-button"
                  >
                    Ouvrir
                  </a>
                </div>
              ))}

            </div>

          ) : (

            <div className="empty-documents">
              <div>📂</div>
              <p>
                Aucun document n'a encore été ajouté.
              </p>
            </div>

          )}

          {/* UPLOAD SLOTS FOR MISSING DOCUMENTS */}
          {[1, 2]
            .filter(
              (documentNumber) =>
                !order.documents?.some(
                  (document) =>
                    document.document_number === documentNumber
                )
            )
            .map((documentNumber) => (
              <div className="upload-slot" key={documentNumber}>
                <div className="upload-slot-header">
                  <strong>Document {documentNumber} requis</strong>
                </div>

                <div className="upload-slot-controls">
                  <input
                    type="file"
                    accept="application/pdf"
                    onChange={(event) =>
                      handleFileSelect(documentNumber, event.target.files)
                    }
                  />

                  <button
                    type="button"
                    className="upload-button"
                    onClick={() => uploadDocument(documentNumber)}
                    disabled={uploading[documentNumber]}
                  >
                    {uploading[documentNumber]
                      ? "Téléversement..."
                      : "Téléverser le document"}
                  </button>
                </div>

                {uploadError[documentNumber] && (
                  <div className="upload-error">
                    {uploadError[documentNumber]}
                  </div>
                )}
              </div>
            ))}

        </section>

        {/* PILOT VALIDATION */}
        <section className="detail-card">

          <div className="card-header">
            <h3>Validation du pilote</h3>
          </div>

          <div className="review-info">

            {order.pilot_reviewed_at ? (

              <>
                <div className="review-success">
                  ✓ Commande examinée
                </div>

                <p>
                  Date de validation :{" "}
                  {new Date(
                    order.pilot_reviewed_at
                  ).toLocaleString("fr-FR")}
                </p>

                {order.pilot_notes && (
                  <div className="pilot-notes">
                    <strong>Notes du pilote</strong>
                    <p>{order.pilot_notes}</p>
                  </div>
                )}
              </>

            ) : (

              <>
                <div className="review-pending">
                  ⏳ Cette commande n'a pas encore été examinée.
                </div>

                <p>
                  Vérifiez la configuration et la référence
                  avant de valider la commande.
                </p>

                <textarea
                  className="pilot-note-input"
                  placeholder="Ajouter une note (facultatif)..."
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  rows={4}
                />

                <button
                  className="primary-action"
                  onClick={validateOrder}
                  disabled={validating}
                >
                  {validating
                    ? "Validation..."
                    : "✓ Valider la commande"}
                </button>
              </>

            )}

          </div>
        </section>

      </main>
    </div>
  );
}

export default PilotOrderDetail;