import L from "leaflet";

// 🟥 Pending
const redIcon = new L.Icon({
  iconUrl: "https://maps.google.com/mapfiles/ms/icons/red-dot.png",
  iconSize: [32, 32]
});

// 🟡 In Progress
const yellowIcon = new L.Icon({
  iconUrl: "https://maps.google.com/mapfiles/ms/icons/yellow-dot.png",
  iconSize: [32, 32]
});

// 🟢 Resolved
const greenIcon = new L.Icon({
  iconUrl: "https://maps.google.com/mapfiles/ms/icons/green-dot.png",
  iconSize: [32, 32]
});

export const getIcon = (status) => {
  if (status === "Resolved") return greenIcon;
  if (status === "In Progress") return yellowIcon;
  return redIcon;
};