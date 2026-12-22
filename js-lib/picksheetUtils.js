import { getServiceUrl } from "./urlConfig.js";

export async function getPickSheet() {
  const lambdaURL = await getServiceUrl("getPickSheet");
  const response = await fetch(lambdaURL, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  return response.json(); // parse JSON directly
}

// Source - https://stackoverflow.com/a/60377870
// Posted by dabeng
// Retrieved 2026-03-25, License - CC BY-SA 4.0

export function export2txt(picksData) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(picksData, null, 2)], {
      type: "application/json",
    }),
  );
  console.log("Generated blob URL:", a.href);
  a.setAttribute("download", "picks.json");
  document.body.appendChild(a);
  a.click();
  console.log("Download triggered for picks.json");
  document.body.removeChild(a);
}

// If a game is completed, disable its checkboxes
// If a game is completed, indicate it visually by changing its row color
export function renderPickSheet(items, completedGames) {
  const domain = "https://my-fbp.com";
  return items
    .filter(
      (item) =>
        item &&
        item.GameId &&
        item.Away &&
        item.Home &&
        item.Underdog &&
        item.Spread,
    )
    .map((item, index) => {
      const gameClass = index % 2 === 0 ? "game-even" : "game-odd";
      const isCompleted = completedGames.some((game) => game.GameId === item.GameId);
      const completedClass = isCompleted ? "game-completed" : "";
      const tooltipText = isCompleted ? "This game has been completed and cannot be edited" : "";
      const tooltipAttr = tooltipText ? `data-tooltip="${tooltipText}"` : "";
      const spreadRow =
        item.Underdog === "H"
          ? `<tr class="${gameClass} ${completedClass}" ${tooltipAttr}><td></td><td></td><td id="${item.GameId}-H-spread">+${item.Spread}</td><td></td></tr>`
          : item.Underdog === "A"
            ? `<tr class="${gameClass} ${completedClass}" ${tooltipAttr}><td></td><td id="${item.GameId}-A-spread">+${item.Spread}</td><td></td><td></td></tr>`
            : "";

      return `
      <tr class="${gameClass} ${completedClass}" data-gameid="${item.GameId}" ${tooltipAttr}>
        <td>
          <label class="container">
            <input type="checkbox" id="${item.GameId}A" name="${item.GameId}" 
            value="A" class="pick-checkbox pick-A"
              ${completedGames.some((game) => game.GameId === item.GameId) ? "disabled" : ""}>
            <span class="checkmark"></span>
          </label>
        </td>
        <td>
          <img src="${domain}/images/${item.Away}.gif" data-pick="${item.GameId}A" class="pick-img pick-A" width="30" height="30" alt="${item.Away}">
        </td>
        <td>
          <img src="${domain}/images/${item.Home}.gif" data-pick="${item.GameId}H" class="pick-img pick-H" width="30" height="30" alt="${item.Home}">
        </td>
        <td style="text-align:center" class="fa fa-align-center" aria-hidden="true">
          <label class="container">
            <input type="checkbox" id="${item.GameId}H" name="${item.GameId}" value="H" class="pick-checkbox pick-H"
              ${completedGames.some((game) => game.GameId === item.GameId) ? "disabled" : ""}>
            <span class="checkmark"></span>
          </label>
        </td>
      </tr>
      <tr class="${gameClass} ${completedClass}" ${tooltipAttr}>
        <td></td>
        <td>${item.Away}</td>
        <td>${item.Home}</td>
        <td></td>
      </tr>
      ${spreadRow}
      `;
    })
    .join("");
}

function checkAwayTeam(checkboxId) {
  console.log("checkAwayTeam called with checkboxId:", checkboxId);
  const checkbox = document.getElementById(checkboxId);
  if (checkbox) {
    checkbox.checked = true;
  }
}
window.checkAwayTeam = checkAwayTeam;

function checkHomeTeam(checkboxId) {
  console.log("checkHomeTeam called with checkboxId:", checkboxId);
  const checkbox = document.getElementById(checkboxId);
  if (checkbox) {
    checkbox.checked = true;
  }
}
window.checkHomeTeam = checkHomeTeam;

export function getHomeandAwayPicks(checkBoxName) {
  const checkboxes = document.getElementsByName(checkBoxName);
  let picks = [];
  checkboxes.forEach((checkbox) => {
    if (checkbox.checked) {
      picks.push(checkbox.value);
    }
  });
  return picks;
}

export function getCheckedRadioPicks(formId) {
  const form = document.getElementById(formId);

  const checkedRadios = form.querySelectorAll('input[type="checkbox"]:checked');

  // returns one entry per game (because each game has its own checkbox group name)
  return Array.from(checkedRadios, (r) => ({
    gameId: r.name.replace(/^pick_/, ""), // if you used name="pick_<GameId>"
    value: r.value, // e.g. "123A" or "123H"
  }));
}

export function getPicks(formId) {
  const form = document.getElementById(formId);

  // Find the first checkbox in each game group in DOM order.
  // Each group appears twice (A and H), so we dedupe by name.
  const checkboxes = form.querySelectorAll('input[type="checkbox"]');

  const seen = new Set();
  const gameNamesInOrder = [];

  for (const r of checkboxes) {
    if (!seen.has(r.name)) {
      seen.add(r.name);
      gameNamesInOrder.push(r.name); // r.name is your GameId
    }
  }

  // For each game (in table order), pick the checked value ("A" or "H")
  let out = "";
  for (const gameId of gameNamesInOrder) {
    const checked = form.querySelector(
      `input[type="checkbox"][name="${CSS.escape(gameId)}"]:checked`,
    );
    out += checked ? checked.value : "?"; // putting the ? in to flag missing picks.
  }
  // I think you just want to return here.  Missing picks are handled
  // when the pool closes, unless the user comes back to edit the picks.
  return out; // e.g. "HAHA?"
}
