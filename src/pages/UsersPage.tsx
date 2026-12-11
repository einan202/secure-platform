import { useEffect, useState } from "react";
import { createUser, deleteUser, getUsers, updateUser } from "../api";
import { User } from "../types";

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState("");
  // The user whose deletion is waiting for a second click. Only one at a time.
  const [confirmingId, setConfirmingId] = useState<string | null>(null);

  const reload = () => getUsers().then(setUsers).catch((err: Error) => setError(err.message));

  useEffect(() => {
    reload();
  }, []);

  const [showForm, setShowForm] = useState(false);
  const [newEmail, setNewEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("analyst");

  const handleAddUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await createUser({ email: newEmail, password: newPassword, role: newRole });
      setNewEmail("");
      setNewPassword("");
      setNewRole("analyst");
      setShowForm(false);
    } catch (err) {
      setError((err as Error).message);
    }
    // Re-read in every case: after a timeout the user may or may not exist.
    await reload();
  };

  const handleUpdate = async (id: string, changes: { role?: string; status?: string }) => {
    setError("");
    try {
      await updateUser(id, changes);
    } catch (err) {
      setError((err as Error).message);
    }
    await reload();
  };

  const handleDelete = async (id: string) => {
    setConfirmingId(null);
    setError("");
    try {
      await deleteUser(id);
    } catch (err) {
      setError((err as Error).message);
    }
    await reload();
  };

  return (
    <div className="page-container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <h1>User Management</h1>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "Add User"}
        </button>
      </div>

      {error && <p role="alert" style={{ color: "red", marginBottom: 12 }}>{error}</p>}

      {showForm && (
        <div style={{ border: "1px solid #ddd", padding: 16, marginBottom: 20, background: "#fafafa" }}>
          <h3 style={{ marginBottom: 12 }}>New User</h3>
          <form onSubmit={handleAddUser}>
            <div style={{ marginBottom: 8 }}>
              <label>Email</label>
              <input
                type="email"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                placeholder="user@penguwave.io"
                required
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <label>Temporary password</label>
              <input
                type="password"
                minLength={8}
                maxLength={128}
                autoComplete="new-password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="password"
                required
              />
              <small>At least 8 characters with lowercase, uppercase, number and special character.</small>
            </div>
            <div style={{ marginBottom: 12 }}>
              <label>Role</label>
              <select value={newRole} onChange={(e) => setNewRole(e.target.value)}>
                <option value="admin">Admin</option>
                <option value="analyst">Analyst</option>
                <option value="viewer">Viewer</option>
              </select>
            </div>
            <button type="submit" className="btn-primary">
              Create User
            </button>
          </form>
        </div>
      )}

      <table>
        <thead>
          <tr>
            <th>Email</th>
            <th>Role</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <td>{user.email}</td>
              <td>
                <select
                  aria-label={`Role of ${user.email}`}
                  value={user.role}
                  onChange={(e) => handleUpdate(user.id, { role: e.target.value })}
                >
                  <option value="admin">admin</option>
                  <option value="analyst">analyst</option>
                  <option value="viewer">viewer</option>
                </select>
              </td>
              <td>
                <span style={{ color: user.status === "active" ? "green" : "#999" }}>
                  {user.status}
                </span>{" "}
                <button
                  onClick={() => handleUpdate(user.id, { status: user.status === "active" ? "disabled" : "active" })}
                >
                  {user.status === "active" ? "Disable" : "Enable"}
                </button>
              </td>
              <td>
                {confirmingId === user.id ? (
                  <span role="group" aria-label={`Confirm deleting ${user.email}`}>
                    <span style={{ marginRight: 8 }}>Delete this user?</span>
                    <button onClick={() => handleDelete(user.id)} style={{ color: "red", marginRight: 6 }}>
                      Yes, delete
                    </button>
                    <button onClick={() => setConfirmingId(null)} autoFocus>
                      Cancel
                    </button>
                  </span>
                ) : (
                  <button
                    aria-label={`Delete ${user.email}`}
                    onClick={() => setConfirmingId(user.id)}
                    style={{ color: "red" }}
                  >
                    Delete
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {users.length === 0 && <p style={{ color: "#999" }}>No users.</p>}
    </div>
  );
}
