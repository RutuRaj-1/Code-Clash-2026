import { useTranslation } from "react-i18next";

export function StagePlaceholderPage({
  titleKey,
  descKey,
}: {
  titleKey: string;
  descKey: string;
}) {
  const { t } = useTranslation();

  return (
    <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6">
      <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">{t(titleKey)}</h1>
      <p className="mt-2 text-sm text-[#475569]">{t(descKey)}</p>
    </section>
  );
}
