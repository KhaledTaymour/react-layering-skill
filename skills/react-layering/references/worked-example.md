# Worked example: shipping options

An illustrative refactor (not from the article) showing every layer. Read the shape, not the details.

## Before: one busy component

```tsx
export function ShippingOptions({ cartTotal, country }: { cartTotal: number; country: string }) {
  const [options, setOptions] = useState<{ id: string; label: string; price: number }[]>([]);
  const [selected, setSelected] = useState<string>();

  useEffect(() => {
    fetch(`/api/shipping?country=${country}`)
      .then((r) => r.json())
      .then((raw) =>
        setOptions(
          raw.methods.map((m: any) => ({
            id: m.method_code,
            label: m.carrier_name + " (" + m.eta_days + " days)",
            price: m.price_cents / 100,
          })),
        ),
      );
  }, [country]);

  const freeThreshold = country === "SA" ? 200 : 50;
  const currency = country === "SA" ? "SAR" : "$";

  return (
    <fieldset>
      {options.map((o) => (
        <label key={o.id}>
          <input type="radio" checked={selected === o.id || (!selected && o.id === "std")} onChange={() => setSelected(o.id)} />
          {o.label} — {cartTotal >= freeThreshold && o.id === "std" ? "Free" : `${currency}${o.price.toFixed(2)}`}
        </label>
      ))}
    </fieldset>
  );
}
```

Smells: fetch + reshape in the component; server field names (`method_code`, `price_cents`) in the view file; business rules in JSX (`o.id === "std"` default, free-shipping rule); per-country branches that will spread (`country === "SA"` twice already); untestable without rendering.

## After

```ts
// model/region.ts — variant strategy, plain data + functions
export type Region = { currency: string; freeShippingFrom: number };
export const regions = {
  SA: { currency: "SAR", freeShippingFrom: 200 },
  US: { currency: "$", freeShippingFrom: 50 },
} satisfies Record<string, Region>;
export const regionFor = (code: string): Region => regions[code as keyof typeof regions] ?? regions.US;
```

```ts
// model/shippingOption.ts — domain entity with behaviour
export type ShippingOption = { id: string; carrier: string; etaDays: number; price: number };

export const isDefaultOption = (o: ShippingOption) => o.id === "std";
export const optionLabel = (o: ShippingOption) => `${o.carrier} (${o.etaDays} days)`;
export const priceLabel = (o: ShippingOption, cartTotal: number, region: Region) =>
  isDefaultOption(o) && cartTotal >= region.freeShippingFrom ? "Free" : `${region.currency}${o.price.toFixed(2)}`;
```

```ts
// api/shippingGateway.ts — only file that knows the server shape
type RemoteMethod = { method_code: string; carrier_name: string; eta_days: number; price_cents: number };

const toShippingOption = (m: RemoteMethod): ShippingOption => ({
  id: m.method_code, carrier: m.carrier_name, etaDays: m.eta_days, price: m.price_cents / 100,
});

export async function fetchShippingOptions(country: string): Promise<ShippingOption[]> {
  const res = await fetch(`/api/shipping?country=${encodeURIComponent(country)}`);
  if (!res.ok) throw new Error(`shipping options failed: ${res.status}`);
  const body: { methods: RemoteMethod[] } = await res.json();
  return body.methods.map(toShippingOption);
}
```

```ts
// hooks/useShippingSelection.ts — view state only
export function useShippingSelection(country: string) {
  const query = useQuery({ queryKey: ["shipping", country], queryFn: () => fetchShippingOptions(country) });
  const [picked, setPicked] = useState<string>();
  const options = query.data ?? [];
  const selectedId = picked ?? options.find(isDefaultOption)?.id;
  return { options, selectedId, select: setPicked, isLoading: query.isPending, error: query.error };
}
```

```tsx
// components/ShippingOptions.tsx — thin view
export function ShippingOptions({ cartTotal, country }: { cartTotal: number; country: string }) {
  const region = regionFor(country);
  const { options, selectedId, select } = useShippingSelection(country);
  return (
    <fieldset>
      {options.map((o) => (
        <ShippingOptionRow key={o.id} label={optionLabel(o)} price={priceLabel(o, cartTotal, region)}
          checked={o.id === selectedId} onSelect={() => select(o.id)} />
      ))}
    </fieldset>
  );
}
```

## What the split bought

- `priceLabel`, `regionFor`, `toShippingOption` are unit-testable with no DOM.
- A new country = 1 entry in `regions`; no component changes.
- Backend renames `price_cents` → touch `shippingGateway.ts` only.
- The view reads top to bottom with no business rules in it.

## What was deliberately not done

- No `ShippingStrategy` interface or class hierarchy: a typed record covers 2 fields.
- `ShippingOptionRow` is extracted because the row markup would grow (icons, ETA badges); if it stayed a single `<label>`, inlining it would be fine.
- In a real repo, put these files where the project's conventions say (feature folder etc.), not necessarily `model/` / `api/`.
