import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../api";
import NotificationBell from "../../components/NotificationBell";

function PilotDashboard() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const navigate = useNavigate();

  useEffect(() => {
    loadOrders();
  }, []);

  const loadOrders = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/orders/pilot/");
      setOrders(response.data);
    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.clear();
        navigate("/login");
        return;
      }

      setError("Impossible de charger les commandes.");
    } finally {
      setLoading(false);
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

  return (
    <div className="dashboard-page">

      {/* Header */}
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

      {/* Main */}
      <main className="dashboard-content">

        {/* Page heading */}
        <div className="page-heading">
          <div>
            <h2>Commandes</h2>
            <p>
              Consultez et validez les commandes reçues.
            </p>
          </div>

          <button
            className="refresh-button"
            onClick={loadOrders}
          >
            ↻ Actualiser
          </button>
        </div>

        {/* Statistics */}
        <div className="stats-grid">

          <div className="stat-card">
            <div className="stat-icon">📦</div>

            <div>
              <span>Total commandes</span>
              <strong>{orders.length}</strong>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">⏳</div>

            <div>
              <span>À traiter</span>
              <strong>
                {
                  orders.filter(
                    (order) => order.status === "SUBMITTED"
                  ).length
                }
              </strong>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">✓</div>

            <div>
              <span>Terminées</span>
              <strong>
                {
                  orders.filter(
                    (order) => order.status === "COMPLETED"
                  ).length
                }
              </strong>
            </div>
          </div>

        </div>

        {/* Orders */}
        <section className="orders-section">

          <div className="section-header">
            <div>
              <h3>Liste des commandes</h3>
              <span>
                {orders.length} commande(s)
              </span>
            </div>
          </div>

          {loading && (
            <div className="loading-state">
              Chargement des commandes...
            </div>
          )}

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          {!loading && !error && orders.length === 0 && (
            <div className="empty-state">
              <div className="empty-icon">📦</div>

              <h3>Aucune commande</h3>

              <p>
                Il n'y a actuellement aucune commande à traiter.
              </p>
            </div>
          )}

          {!loading && !error && orders.length > 0 && (
            <div className="orders-table">

              {/* Table header */}
              <div className="table-header">
                <span>ID</span>
                <span>Client</span>
                <span>Référence</span>
                <span>Statut</span>
                <span>Action</span>
              </div>

              {/* Rows */}
              {orders.map((order) => (
                <div
                  className="table-row"
                  key={order.id}
                >
                  <span className="order-id">
                    #{order.id}
                  </span>

                  <span className="customer-name">
                    {order.customer_name}
                  </span>

                  <span className="reference">
                    {order.generated_reference}
                  </span>

                  <span>
                    <span className={getStatusClass(order.status)}>
                      {order.status_label}
                    </span>
                  </span>

                  <span>
                    <button
                      className="view-button"
                      onClick={() =>
                        navigate(`/pilot/${order.id}`)
                      }
                    >
                      Voir
                    </button>
                  </span>
                </div>
              ))}

            </div>
          )}

        </section>

      </main>
    </div>
  );
}

export default PilotDashboard;