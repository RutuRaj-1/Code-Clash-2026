import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { fetchPublicSchemes, type PublicCatalogueItem } from "../api/catalogue";
import { DEFAULT_SECTORS } from "../config/sectors";
import { useSession } from "../state/SessionContext";
import { readPublicSnapshot, writePublicSnapshot } from "../utils/offlineCache";

export function SchemesDiscoveryPage() {
  const { t } = useTranslation();
  const { locale, isOffline } = useSession();
  const [sector, setSector] = useState("");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [limit, setLimit] = useState(20);
  const [items, setItems] = useState<PublicCatalogueItem[]>([]);
  const [cachedAt, setCachedAt] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const id = window.setTimeout(() => setDebouncedQuery(query), 250);
    return () => window.clearTimeout(id);
  }, [query]);

  const load = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      setCachedAt(null);
      try {
        const res = await fetchPublicSchemes({
          sector: sector || undefined,
          q: debouncedQuery || undefined,
          limit,
          signal,
        });
        setItems(res.items);
        if (!sector && !debouncedQuery && res.items.length > 0) {
          writePublicSnapshot("schemes", res.items);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        const snap = readPublicSnapshot<PublicCatalogueItem>("schemes");
        if (snap && !snap.isExpired && snap.items.length > 0) {
          setItems(snap.items);
          setCachedAt(snap.cachedAt);
        } else {
          setError(err instanceof Error ? err.message : "Failed to load schemes");
        }
      } finally {
        setLoading(false);
      }
    },
    [debouncedQuery, limit, sector]
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">
          {t("discovery.schemesTitle")}
        </h1>
        <p className="mt-1 text-sm text-[#475569]">{t("discovery.schemesSubtitle")}</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t("discovery.searchPlaceholder")}
          aria-label={t("discovery.searchPlaceholder")}
          className="min-h-[48px] w-full rounded-xl border border-[#CAD9E4] bg-white px-3.5 text-sm text-[#1B365D] focus:border-[#075A92] focus:outline-none"
        />
        <select
          value={sector}
          onChange={(e) => setSector(e.target.value)}
          aria-label={t("discovery.allSectors")}
          className="min-h-[48px] w-full rounded-xl border border-[#CAD9E4] bg-white px-3.5 text-sm text-[#1B365D] focus:border-[#075A92] focus:outline-none"
        >
          <option value="">{t("discovery.allSectors")}</option>
          {DEFAULT_SECTORS.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </div>

      {loading && (
        <p role="status" className="rounded-xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 text-sm text-[#475569]">
          {t("discovery.loading")}
        </p>
      )}

      {error && (
        <div role="alert" className="flex items-center justify-between gap-3 rounded-xl border border-[#B91C1C]/30 bg-[#FEE2E2] p-4 text-sm text-[#B91C1C]">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void load()}
            className="min-h-[44px] cursor-pointer rounded-xl bg-white px-3 text-xs font-semibold text-[#B91C1C]"
          >
            {t("discovery.retry")}
          </button>
        </div>
      )}

      {cachedAt && (
        <div role="status" className="rounded-xl border border-[#785300]/30 bg-[#FFF4B5] px-3.5 py-2 text-xs text-[#785300]">
          {isOffline ? "Offline mode: " : "Showing cached public directory "}
          (saved {new Date(cachedAt).toLocaleString()}). Cloud AI and live search are unavailable offline.
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <p className="rounded-xl border border-[#CAD9E4] bg-[#F5F9FC] p-5 text-sm text-[#475569]">
          {t("discovery.emptySchemes")}
        </p>
      )}

      {!loading && !error && items.length > 0 && (
        <ul className="grid gap-3">
          {items.map((item) => {
            const title =
              item.title?.translations?.[locale] ??
              item.title?.translations?.["en-IN"] ??
              item.canonical_slug;
            const desc =
              item.short_description?.translations?.[locale] ??
              item.short_description?.translations?.["en-IN"] ??
              "";
            return (
              <li
                key={item.id}
                className="rounded-xl border border-[#CAD9E4] bg-white p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-bold text-[#1B365D]">{title}</h2>
                  <span className="rounded-lg bg-[#E3F2FD] px-2.5 py-0.5 text-xs font-semibold text-[#075A92]">
                    {item.lifecycle_status}
                  </span>
                </div>
                {desc && <p className="mt-1.5 text-sm text-[#475569]">{desc}</p>}
                <div className="mt-2.5 flex items-center gap-3">
                  <Link
                    to={`/schemes/${item.id}`}
                    className="text-xs font-semibold text-[#075A92] underline"
                  >
                    View Details
                  </Link>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      {!loading && items.length >= limit && limit < 100 && (
        <button
          type="button"
          onClick={() => setLimit((l) => Math.min(100, l + 20))}
          className="min-h-[44px] self-center cursor-pointer rounded-xl border border-[#CAD9E4] bg-white px-5 text-xs font-semibold text-[#1B365D]"
        >
          Load More Schemes
        </button>
      )}
    </div>
  );
}
