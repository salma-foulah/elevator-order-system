import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../api";
import NotificationBell from "../../components/NotificationBell";

function SellerDashboard() {
  const [fields, setFields] = useState([]);
  const [customerName, setCustomerName] = useState("");
  const [customerExternalId, setCustomerExternalId] = useState("");
  const [selectedOptions, setSelectedOptions] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [createdOrder, setCreatedOrder] = useState(null);

  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiResult, setAiResult] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    const loadFields = async () => {
      try {
        const response = await api.get("/configurator/fields/");
        setFields(response.data.results || response.data);
      } catch (err) {
        if (err.response?.status === 401) {
          localStorage.clear();
          navigate("/login");
          return;
        }

        setError(
          err.response?.data?.detail ||
            "Impossible de charger les paramètres de configuration."
        );
      } finally {
        setLoading(false);
      }
    };

    loadFields();
  }, [navigate]);

  const logout = () => {
    localStorage.clear();
    navigate("/login");
  };

  const handleOptionChange = (fieldId, optionId) => {
    setSelectedOptions((previous) => ({
      ...previous,
      [fieldId]: optionId ? Number(optionId) : "",
    }));
    setError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setCreatedOrder(null);
    setAiResult(null);
    setAiError("");

    if (!customerName.trim()) {
      setError("Veuillez renseigner le nom du client.");
      return;
    }

    const missingFields = fields.filter(
      (field) => !selectedOptions[field.id]
    );

    if (missingFields.length > 0) {
      setError(
        `Veuillez sélectionner une option pour les ${missingFields.length} paramètre(s) restant(s).`
      );
      return;
    }

    try {
      setSubmitting(true);

      const response = await api.post("/orders/", {
        customer_name: customerName.trim(),
        customer_external_id: customerExternalId.trim(),
        option_ids: fields.map((field) => selectedOptions[field.id]),
      });

      setCreatedOrder(response.data);
      setSuccess("Commande créée et transmise au pilote.");

      setCustomerName("");
      setCustomerExternalId("");
      setSelectedOptions({});
    } catch (err) {
      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError(
        err.response?.data?.message ||
          err.response?.data?.detail ||
          "Impossible de créer la commande."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const analyseWithAI = async () => {
    if (!createdOrder) return;

    try {
      setAiLoading(true);
      setAiError("");

      const response = await api.post(
        `/orders/${createdOrder.id}/ai-analysis/`
      );
      setAiResult(response.data);
    } catch (err) {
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

  const getReferenceClass = (status) => {
    if (status === "EXISTS") return "status ready";
    if (status === "NOT_FOUND") return "status submitted";
    return "status";
  };

  if (loading) {
    return (
      <div className="dashboard-page">
        <div className="loading-container">
          <div className="spinner" />
          <p>Chargement de la configuration...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard-page">
      <header className="dashboard-header">
        <div className="brand-section">
          <div className="brand-icon">E</div>
          <div>
            <h1>Elevator Order System</h1>
            <p>Espace Vendeur</p>
          </div>
        </div>

        <div className="header-actions">
          <NotificationBell />
          <button className="logout-button" onClick={logout}>
          Déconnexion
        </button>
        </div>
      </header>

      <main className="dashboard-content">
        <div className="page-heading">
          <div>
            <h2>Nouvelle commande</h2>
            <p>
              Saisissez les informations client et configurez le tableau de
              commande.
            </p>
          </div>

          <div className="counter-pill">
            {fields.length} paramètres disponibles
          </div>
        </div>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        {createdOrder && (
          <section className="result-card">
            <div className="result-card-header">
              <div>
                <span className="eyebrow">Commande créée</span>
                <h3>Commande #{createdOrder.id}</h3>
              </div>

              <span className="status submitted">
                {createdOrder.status_label || "Soumise"}
              </span>
            </div>

            <div className="result-grid">
              <div className="info-item">
                <span>Client</span>
                <strong>{createdOrder.customer_name}</strong>
              </div>

              <div className="info-item">
                <span>Référence générée</span>
                <strong className="reference">
                  {createdOrder.generated_reference}
                </strong>
              </div>

              <div className="info-item">
                <span>État de la référence</span>
                <strong>
                  <span className={getReferenceClass(createdOrder.reference_status)}>
                    {createdOrder.reference_status_label ||
                      createdOrder.reference_status}
                  </span>
                </strong>
              </div>

              <div className="info-item">
                <span>Prochaine étape</span>
                <strong>Vérification par le pilote</strong>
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

            {(aiLoading || aiError || aiResult) && (
              <div className="ai-analysis-content">
                {aiLoading && (
                  <div className="ai-loading">
                    <div className="spinner"></div>
                    <p>Comparaison des produits existants et analyse IA...</p>
                  </div>
                )}

                {aiError && <div className="error-message">{aiError}</div>}

                {aiResult && !aiLoading && (
                  <>
                    {aiResult.ai_analysis && (
                      <>
                        <div className="info-grid">
                          <div className="info-item">
                            <span>Classification</span>
                            <strong>
                              {classificationLabel(
                                aiResult.ai_analysis.classification
                              )}
                            </strong>
                          </div>

                          <div className="info-item">
                            <span>Niveau d'attention</span>
                            <strong>
                              {attentionLabel(
                                aiResult.ai_analysis.attention_level
                              )}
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
                              {aiResult.ai_analysis.key_differences.map(
                                (item) => (
                                  <li key={item}>{item}</li>
                                )
                              )}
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
                  </>
                )}
              </div>
            )}
          </section>
        )}

        <form onSubmit={handleSubmit}>
          <section className="detail-card">
            <div className="card-header">
              <div>
                <h3>Informations client</h3>
                <span>Les informations seront conservées avec la commande.</span>
              </div>
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label htmlFor="customerName">Nom du client *</label>
                <input
                  id="customerName"
                  type="text"
                  value={customerName}
                  onChange={(event) => setCustomerName(event.target.value)}
                  placeholder="Ex. Client Test"
                />
              </div>

              <div className="form-group">
                <label htmlFor="customerExternalId">
                  Identifiant externe
                </label>
                <input
                  id="customerExternalId"
                  type="text"
                  value={customerExternalId}
                  onChange={(event) =>
                    setCustomerExternalId(event.target.value)
                  }
                  placeholder="Ex. CLIENT-002"
                />
              </div>
            </div>
          </section>

          <section className="detail-card">
            <div className="card-header">
              <div>
                <h3>Configuration du produit</h3>
                <span>Sélectionnez une option pour chaque paramètre.</span>
              </div>
              <span className="card-count">{fields.length} / 11</span>
            </div>

            <div className="configuration-grid">
              {fields.map((field, index) => (
                <div className="configuration-form-item" key={field.id}>
                  <label htmlFor={`field-${field.id}`}>
                    <span className="field-number">{index + 1}</span>
                    {field.name}
                  </label>

                  <select
                    id={`field-${field.id}`}
                    value={selectedOptions[field.id] || ""}
                    onChange={(event) =>
                      handleOptionChange(field.id, event.target.value)
                    }
                  >
                    <option value="">Sélectionner une option...</option>
                    {field.options.map((option) => (
                      <option key={option.id} value={option.id}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </section>

          <div className="form-actions">
            <button
              type="submit"
              className="primary-action"
              disabled={submitting}
            >
              {submitting ? "Création..." : "Soumettre la commande"}
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}

export default SellerDashboard;
