import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="panel notfound">
      <div className="notfound-code">404</div>
      <h1>This penguin got lost at sea</h1>
      <p>The page you're looking for doesn't exist or has been moved.</p>
      <Link to="/events" className="btn btn-primary">
        Back to events
      </Link>
    </div>
  );
}
