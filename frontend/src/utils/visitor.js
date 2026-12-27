
const VISITOR_KEY = "novafind_visitor_id";

export const getVisitorId = () => {
  let visitorId = localStorage.getItem(VISITOR_KEY);

  if (!visitorId) {
    visitorId =
      typeof crypto !== "undefined" &&
      typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `visitor_${Date.now()}_${Math.random()
            .toString(36)
            .slice(2)}`;

    localStorage.setItem(VISITOR_KEY, visitorId);
  }

  return visitorId;
};
