import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../api";
import NotificationBell from "../../components/NotificationBell";

function ProductionDashboard() {
  const [orders, setOrders] = useState([]);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const navigate = useNavigate();

  const loadOrders = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/orders/production/");
      setOrders(response.data.results || response.data);
    } catch (err) {
      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError(
        err.response?.data?.detail ||
          "Impossible de récupérer les commandes."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
  }, []);

  const loadDetail = async (orderId) => {
    try {
      setDetailLoading(true);
      setError("");

      const response = await api.get(`/orders/production/${orderId}/`);
      setSelectedOrder(response.data);
    } catch (err) {
      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError(
        err.response?.data?.detail ||
          "Impossible de charger le détail de la commande."
      );
    } finally {
      setDetailLoading(false);
    }
  };

  const runAction = async (orderId, action, label) => {
    try {
      setActionLoading(action);
      setError("");
      setSuccess("");

      await api.post(`/orders/production/${orderId}/${action}/`, {
        note: "",
      });

      await loadOrders();

      if (action === "start") {
        setSuccess(`Commande #${orderId} : production démarrée.`);
      } else {
        setSuccess(`Commande #${orderId} : production terminée.`);
        setSelectedOrder(null);
      }
    } catch (err) {
      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError(
        err.response?.data?.message ||
          err.response?.data?.detail ||
          `Impossible de ${label.toLowerCase()} la production.`
      );
    } finally {
      setActionLoading("");
    }
  };

  const logout = () => {
    localStorage.clear();
    navigate("/login");
  };

  const getStatusClass = (status) => {
    switch (status) {
      case "READY_FOR_PRODUCTION":
        return "status ready";
      case "IN_PRODUCTION":
        return "status production";
      default:
        return "status";
    }
  };

  const readyCount = orders.filter(
    (order) => order.status === "READY_FOR_PRODUCTION"
  ).length;

  const inProductionCount = orders.filter(
    (order) => order.status === "IN_PRODUCTION"
  ).length;

  return (
    <div className="dashboard-page">
      <header className="dashboard-header">
        <div className="brand-section">
          <div className="brand-icon">E</div>
          <div>
            <h1>Elevator Order System</h1>
            <p>Espace Production</p>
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
            <h2>Suivi de production</h2>
            <p>Gérez les commandes prêtes et actuellement en production.</p>
          </div>

          <button className="refresh-button" onClick={loadOrders}>
            ↻ Actualiser
          </button>
        </div>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">📋</div>
            <div>
              <span>Total à traiter</span>
              <strong>{orders.length}</strong>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">✓</div>
            <div>
              <span>Prêtes</span>
              <strong>{readyCount}</strong>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">⚙</div>
            <div>
              <span>En production</span>
              <strong>{inProductionCount}</strong>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="loading-container">
            <div className="spinner" />
            <p>Chargement des commandes...</p>
          </div>
        ) : orders.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📦</div>
            <h3>Aucune commande</h3>
            <p>Aucune commande n'est actuellement prête ou en production.</p>
          </div>
        ) : (
          <section className="orders-section">
            <div className="section-header">
              <div>
                <h3>Commandes de production</h3>
                <span>{orders.length} commande(s)</span>
              </div>
            </div>

            <div className="orders-table">
              <div className="table-header production-table">
                <span>ID</span>
                <span>Client</span>
                <span>Référence</span>
                <span>Statut</span>
                <span>Action</span>
              </div>

              {orders.map((order) => (
                <div className="table-row production-table" key={order.id}>
                  <span className="order-id">#{order.id}</span>
                  <span className="customer-name">{order.customer_name}</span>
                  <span className="reference">
                    {order.generated_reference}
                  </span>
                  <span>
                    <span className={getStatusClass(order.status)}>
                      {order.status_label}
                    </span>
                  </span>
                  <span className="action-group">
                    <button
                      className="view-button"
                      onClick={() => loadDetail(order.id)}
                    >
                      Voir
                    </button>

                    {order.status === "READY_FOR_PRODUCTION" && (
                      <button
                        className="primary-small-button"
                        onClick={() =>
                          runAction(
                            order.id,
                            "start",
                            "démarrer"
                          )
                        }
                        disabled={actionLoading !== ""}
                      >
                        {actionLoading === "start"
                          ? "..."
                          : "Démarrer"}
                      </button>
                    )}

                    {order.status === "IN_PRODUCTION" && (
                      <button
                        className="success-small-button"
                        onClick={() =>
                          runAction(
                            order.id,
                            "complete",
                            "terminer"
                          )
                        }
                        disabled={actionLoading !== ""}
                      >
                        {actionLoading === "complete"
                          ? "..."
                          : "Terminer"}
                      </button>
                    )}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {selectedOrder && (
          <section className="detail-card production-detail-card">
            <div className="detail-title">
              <div>
                <span className="eyebrow">
                  Commande #{selectedOrder.id}
                </span>
                <h2>{selectedOrder.customer_name}</h2>
                <p>{selectedOrder.generated_reference}</p>
              </div>

              <button
                className="logout-button"
                onClick={() => setSelectedOrder(null)}
              >
                Fermer
              </button>
            </div>

            {detailLoading ? (
              <div className="loading-container compact">
                <div className="spinner" />
                <p>Chargement...</p>
              </div>
            ) : (
              <>
                <div className="info-grid">
                  <div className="info-item">
                    <span>Statut</span>
                    <strong>{selectedOrder.status_label}</strong>
                  </div>
                  <div className="info-item">
                    <span>Vendeur</span>
                    <strong>{selectedOrder.seller_username}</strong>
                  </div>
                  <div className="info-item">
                    <span>Référence</span>
                    <strong className="reference">
                      {selectedOrder.generated_reference}
                    </strong>
                  </div>
                  <div className="info-item">
                    <span>Documents</span>
                    <strong>
                      {selectedOrder.documents?.length || 0} / 2
                    </strong>
                  </div>
                </div>

                <div className="subsection">
                  <h3>Configuration</h3>
                  <div className="configuration-list">
                    {selectedOrder.configurations?.map((item) => (
                      <div
                        className="configuration-item"
                        key={item.display_order}
                      >
                        <div className="configuration-number">
                          {item.display_order}
                        </div>
                        <div className="configuration-info">
                          <span>{item.category_name}</span>
                          <strong>{item.option_label}</strong>
                        </div>
                        <div className="configuration-code">
                          {item.option_code || "—"}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="subsection">
                  <h3>Historique des statuts</h3>
                  <div className="timeline">
                    {selectedOrder.status_history?.length ? (
                      selectedOrder.status_history.map((item) => (
                        <div className="timeline-item" key={item.id}>
                          <div className="timeline-dot" />
                          <div>
                            <strong>{item.new_status_label}</strong>
                            <span>
                              {new Date(item.changed_at).toLocaleString(
                                "fr-FR"
                              )}{" "}
                              — {item.changed_by_username}
                            </span>
                            {item.note && <p>{item.note}</p>}
                          </div>
                        </div>
                      ))
                    ) : (
                      <p className="muted">Aucun historique disponible.</p>
                    )}
                  </div>
                </div>
              </>
            )}
          </section>
        )}
      </main>
    </div>
  );
}

export default ProductionDashboard;
