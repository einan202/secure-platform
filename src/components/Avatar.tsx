// Initials in a circle, coloured by role. Hidden from screen readers: the email next to it says the same.
export default function Avatar({ email, role }: { email: string; role: string }) {
  const initials = email.split("@")[0].replace(/[^a-z0-9]/gi, "").slice(0, 2).toUpperCase() || "?";
  return (
    <span className={`avatar avatar-${role}`} aria-hidden="true">
      {initials}
    </span>
  );
}
