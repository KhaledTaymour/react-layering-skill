import { useEffect, useState } from "react";

// Lets a user pick a subscription plan. Used on the billing page.
export function PlanPicker({ tenant, seats }: { tenant: string; seats: number }) {
  const [plans, setPlans] = useState<any[]>([]);
  const [chosen, setChosen] = useState<string | null>(null);
  const [annual, setAnnual] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`/api/plans?tenant=${tenant}`)
      .then((r) => r.json())
      .then((data) => {
        setPlans(
          data.items.map((p: any) => ({
            code: p.plan_code,
            name: p.display_name,
            perSeat: p.unit_amount_minor / 100,
            maxSeats: p.seat_limit,
          })),
        );
      })
      .catch(() => setError("Could not load plans"));
  }, [tenant]);

  const currency = tenant === "acme-eu" ? "€" : tenant === "acme-sa" ? "SAR " : "$";
  const vatRate = tenant === "acme-eu" ? 0.2 : tenant === "acme-sa" ? 0.15 : 0;

  if (error) return <p role="alert">{error}</p>;

  return (
    <div>
      <label>
        <input type="checkbox" checked={annual} onChange={() => setAnnual(!annual)} /> Pay annually (2 months free)
      </label>
      <ul>
        {plans
          .filter((p) => p.maxSeats == null || p.maxSeats >= seats)
          .map((p) => {
            const monthly = p.perSeat * seats;
            const net = annual ? monthly * 10 : monthly;
            const gross = net * (1 + vatRate);
            return (
              <li key={p.code}>
                <label>
                  <input
                    type="radio"
                    name="plan"
                    checked={chosen === p.code || (chosen === null && p.code === "team")}
                    onChange={() => setChosen(p.code)}
                  />
                  {p.name} — {currency}
                  {gross.toFixed(2)} {annual ? "/year" : "/month"}
                  {tenant === "acme-eu" || tenant === "acme-sa" ? " incl. VAT" : ""}
                </label>
              </li>
            );
          })}
      </ul>
    </div>
  );
}
