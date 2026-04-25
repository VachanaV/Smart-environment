import L from "leaflet";

export const getIcon = (severity, status) => {
  let color = "yellow";

  if (status === "Resolved") color = "green";
  else if (status === "In Progress") color = "blue";
  else if (severity === "High") color = "red";
  else if (severity === "Medium") color = "orange";

  return new L.Icon({
    iconUrl: `https://maps.google.com/mapfiles/ms/icons/${color}-dot.png`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32]
  });
};