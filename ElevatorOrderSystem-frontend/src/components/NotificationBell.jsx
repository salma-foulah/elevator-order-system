import { useEffect, useRef, useState } from "react";
import api from "../api";

function timeAgo(isoDate) {
  const seconds = Math.floor((Date.now() - new Date(isoDate)) / 1000);

  if (seconds < 60) return "à l'instant";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `il y a ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `il y a ${hours} h`;
  const days = Math.floor(hours / 24);
  return `il y a ${days} j`;
}

function NotificationBell() {
  const [notifications, setNotifications] = useState([]);
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);

  const loadNotifications = async () => {
    try {
      const response = await api.get("/notifications/");
      setNotifications(response.data.results || response.data);
    } catch {
      // Silently ignore: the bell should never break the page it lives on.
    }
  };

  useEffect(() => {
    loadNotifications();
    const interval = setInterval(loadNotifications, 15000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markOneRead = async (notification) => {
    if (notification.is_read) return;

    setNotifications((previous) =>
      previous.map((n) =>
        n.id === notification.id ? { ...n, is_read: true } : n
      )
    );

    try {
      await api.post(`/notifications/${notification.id}/read/`);
    } catch {
      loadNotifications();
    }
  };

  const markAllRead = async () => {
    setNotifications((previous) =>
      previous.map((n) => ({ ...n, is_read: true }))
    );

    try {
      await api.post("/notifications/read-all/");
    } catch {
      loadNotifications();
    }
  };

  return (
    <div className="notification-bell" ref={containerRef}>
      <button
        type="button"
        className="notification-bell-button"
        onClick={() => setOpen((value) => !value)}
      >
        🔔
        {unreadCount > 0 && (
          <span className="notification-badge">{unreadCount}</span>
        )}
      </button>

      {open && (
        <div className="notification-panel">
          <div className="notification-panel-header">
            <strong>Notifications</strong>
            {unreadCount > 0 && (
              <button type="button" onClick={markAllRead}>
                Tout marquer comme lu
              </button>
            )}
          </div>

          {notifications.length === 0 ? (
            <div className="notification-empty">
              Aucune notification pour le moment.
            </div>
          ) : (
            <div className="notification-list">
              {notifications.map((notification) => (
                <div
                  key={notification.id}
                  className={
                    notification.is_read
                      ? "notification-item"
                      : "notification-item unread"
                  }
                  onClick={() => markOneRead(notification)}
                >
                  <div className="notification-item-title">
                    {notification.title}
                  </div>
                  <div className="notification-item-message">
                    {notification.message}
                  </div>
                  <div className="notification-item-time">
                    {timeAgo(notification.created_at)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default NotificationBell;
