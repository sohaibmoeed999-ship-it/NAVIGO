import { ShieldAlert } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <div
      role="region"
      aria-label="Legal and non-government disclaimer"
      className="sticky top-0 z-40 border-b border-amber-300 bg-amber-50 px-4 py-2 text-xs text-amber-950 sm:text-sm"
    >
      <div className="mx-auto flex max-w-7xl items-center gap-2.5">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
        <p className="leading-snug">
          <strong className="font-semibold">Independent Self-Service Tool:</strong>{" "}
          NAVIGO is an independent self-service informational tool, not an official
          government or embassy portal. Verify final deadlines and fees on official
          portals. <span className="font-medium">Note: Pakistan has no APS office.</span>
        </p>
      </div>
    </div>
  );
}
