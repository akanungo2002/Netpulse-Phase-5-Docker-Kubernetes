import { useEffect, useState } from "react";
import "./App.css";

const emptyForm = { name: "", address: "", description: "" };

export default function App() {
  const [health, setHealth] = useState("checking");
  const [devices, setDevices] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [editingAddress, setEditingAddress] = useState(null);
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);

  const refresh = () => {
    fetch("/api/health")
      .then(response => response.json())
      .then(data => setHealth(data.status))
      .catch(() => setHealth("unavailable"));

    Promise.all([
      fetch("/api/devices").then(response => response.json()),
      fetch("/api/alerts").then(response => response.json()),
    ])
      .then(([deviceData, alertData]) => {
        setDevices(deviceData);
        setAlerts(alertData);
        setUpdatedAt(new Date());
      })
      .catch(() => {
        setDevices([]);
        setAlerts([]);
      });
  };

  useEffect(() => {
    refresh();
    const interval = window.setInterval(refresh, 30000);
    return () => window.clearInterval(interval);
  }, []);

  const openAdd = () => {
    setEditingAddress(null);
    setForm(emptyForm);
    setNotice("");
    setFormOpen(true);
  };

  const openEdit = device => {
    setEditingAddress(device.address);
    setForm({ name: device.name, address: device.address, description: device.description });
    setNotice("");
    setFormOpen(true);
  };

  const closeForm = () => {
    setEditingAddress(null);
    setForm(emptyForm);
    setFormOpen(false);
  };

  const saveDevice = async event => {
    event.preventDefault();
    setSaving(true);
    setNotice("");

    try {
      const url = editingAddress
        ? `/api/devices/${encodeURIComponent(editingAddress)}`
        : "/api/devices";
      const response = await fetch(url, {
        method: editingAddress ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Unable to save device");
      }

      const message = editingAddress ? "Device updated" : "Device added";
      closeForm();
      setNotice(message);
      refresh();
    } catch (error) {
      setNotice(error.message);
    } finally {
      setSaving(false);
    }
  };

  const deleteDevice = async device => {
    if (!window.confirm(`Delete ${device.name} (${device.address})?`)) return;

    try {
      const response = await fetch(`/api/devices/${encodeURIComponent(device.address)}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Unable to delete device");
      }
      setNotice("Device deleted");
      refresh();
    } catch (error) {
      setNotice(error.message);
    }
  };

  const criticalCount = alerts.filter(alert => alert.severity === "critical").length;
  const warningCount = alerts.filter(alert => alert.severity === "warning").length;
  const isHealthy = health === "ok";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">N</div>
          <div>
            <div className="brand-name">NetPulse</div>
            <div className="brand-context">Network Operations</div>
          </div>
        </div>
        <div className="health">
          <span className={`health-dot ${isHealthy ? "" : "offline"}`} />
          API {isHealthy ? "Operational" : health === "checking" ? "Checking" : "Unavailable"}
        </div>
      </header>

      <main className="dashboard">
        <div className="page-heading">
          <div>
            <h1>Operations Overview</h1>
            <p>Cisco infrastructure inventory and active events</p>
          </div>
          <div className="last-updated">
            {updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : "Loading data"}
          </div>
        </div>

        {notice && <div className="notice" role="status">{notice}</div>}

        <section className="summary-grid" aria-label="Network summary">
          <div className="summary-card">
            <div className="summary-label">Managed devices</div>
            <div className="summary-value">{devices.length}</div>
          </div>
          <div className="summary-card alert-card">
            <div className="summary-label">Critical alerts</div>
            <div className="summary-value">{criticalCount}</div>
          </div>
          <div className="summary-card warning-card">
            <div className="summary-label">Warnings</div>
            <div className="summary-value">{warningCount}</div>
          </div>
          <div className="summary-card ok-card">
            <div className="summary-label">Active events</div>
            <div className="summary-value">{alerts.length}</div>
          </div>
        </section>

        <div className="content-grid">
          <section className="panel">
            <div className="panel-header">
              <div className="panel-title">
                <h2>Device inventory</h2>
                <span className="count-badge">{devices.length}</span>
              </div>
              <button className="primary-button" type="button" onClick={openAdd}>+ Add device</button>
            </div>
            {devices.length ? (
              <div className="table-wrap">
                <table className="device-table">
                  <thead>
                    <tr>
                      <th>Device</th>
                      <th>Address</th>
                      <th>Description</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {devices.map(device => (
                      <tr key={device.address}>
                        <td className="device-name">{device.name}</td>
                        <td className="device-address">{device.address}</td>
                        <td>{device.description}</td>
                        <td><span className="status-label">Monitored</span></td>
                        <td>
                          <div className="row-actions">
                            <button className="action-button" type="button" onClick={() => openEdit(device)}>Edit</button>
                            <button className="action-button danger" type="button" onClick={() => deleteDevice(device)}>Delete</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="empty-state">No devices collected yet.</p>
            )}
          </section>

          <section className="panel">
            <div className="panel-header">
              <div className="panel-title">
                <h2>Recent alerts</h2>
                <span className="count-badge">{alerts.length}</span>
              </div>
            </div>
            {alerts.length ? (
              <ul className="alert-list">
                {alerts.map(alert => (
                  <li className="alert-item" key={alert.id || `${alert.device_address}-${alert.message}`}>
                    <span className={`severity-bar ${alert.severity}`} aria-hidden="true" />
                    <div className="alert-main">
                      <div className="alert-meta">
                        <span className="alert-severity">{alert.severity}</span>
                        <span className="alert-address">{alert.device_address}</span>
                      </div>
                      <div className="alert-message">{alert.message}</div>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="empty-state">No alerts recorded.</p>
            )}
          </section>
        </div>
      </main>

      {formOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={event => event.target === event.currentTarget && closeForm()}>
          <form className="device-modal" onSubmit={saveDevice}>
            <div className="modal-header">
              <h2>{editingAddress ? "Edit device" : "Add device"}</h2>
              <button className="modal-close" type="button" aria-label="Close" onClick={closeForm}>×</button>
            </div>
            <div className="modal-body">
              {notice && notice !== "Device added" && notice !== "Device updated" && notice !== "Device deleted" && (
                <div className="form-error" role="alert">{notice}</div>
              )}
              <label>
                Device name
                <input
                  required
                  value={form.name}
                  onChange={event => setForm({ ...form, name: event.target.value })}
                  placeholder="edge-sw-02"
                />
              </label>
              <label>
                IP address
                <input
                  required
                  value={form.address}
                  onChange={event => setForm({ ...form, address: event.target.value })}
                  placeholder="192.168.10.22"
                  disabled={editingAddress !== null}
                />
              </label>
              <label>
                Description
                <input
                  value={form.description}
                  onChange={event => setForm({ ...form, description: event.target.value })}
                  placeholder="Cisco Catalyst access switch"
                />
              </label>
            </div>
            <div className="modal-actions">
              <button className="action-button" type="button" onClick={closeForm}>Cancel</button>
              <button className="primary-button" type="submit" disabled={saving}>{saving ? "Saving..." : "Save device"}</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
