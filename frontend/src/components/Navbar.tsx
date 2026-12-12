import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import Avatar from "./Avatar";
import { EventsIcon, LogoIcon, LogoutIcon, UsersIcon } from "./Icons";

const linkClass = ({ isActive }: { isActive: boolean }) => (isActive ? "nav-link active" : "nav-link");

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <aside className="sidebar">
      <Link to="/events" className="brand">
        <span className="brand-mark">
          <LogoIcon />
        </span>
        PenguWave
      </Link>

      <nav className="nav" aria-label="Main">
        <NavLink to="/events" className={linkClass}>
          <EventsIcon />
          Events
        </NavLink>
        {user?.role === "admin" && (
          <NavLink to="/users" className={linkClass}>
            <UsersIcon />
            Users
          </NavLink>
        )}
      </nav>

      {user && (
        <div className="sidebar-footer">
          <div className="account">
            <Avatar email={user.email} role={user.role} />
            <div className="account-text">
              <div className="account-email">{user.email}</div>
              <div className="account-role">{user.role}</div>
            </div>
          </div>
          <button onClick={logout} className="btn btn-sm">
            <LogoutIcon />
            Log out
          </button>
        </div>
      )}
    </aside>
  );
}
