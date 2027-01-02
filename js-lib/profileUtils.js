const PROFILE_IMAGE_SIZE = 64;
const MAX_PROFILE_IMAGE_BYTES = 5 * 1024 * 1024;
const ACCEPTED_PROFILE_IMAGE_TYPES = new Set(["image/jpeg", "image/png"]);

export function validateProfileImage(file) {
  if (!file) {
    return "Please choose an image.";
  }
  if (!ACCEPTED_PROFILE_IMAGE_TYPES.has(file.type)) {
    return "Choose a JPEG or PNG image.";
  }
  if (file.size > MAX_PROFILE_IMAGE_BYTES) {
    return "Profile image must be 5 MB or smaller.";
  }
  return "";
}

export async function createProfileThumbnail(file) {
  const validationError = validateProfileImage(file);
  if (validationError) {
    throw new Error(validationError);
  }

  const sourceUrl = URL.createObjectURL(file);
  try {
    const image = await loadImage(sourceUrl);
    const canvas = document.createElement("canvas");
    canvas.width = PROFILE_IMAGE_SIZE;
    canvas.height = PROFILE_IMAGE_SIZE;

    const context = canvas.getContext("2d");
    if (!context) {
      throw new Error("Profile image preview is not supported by this browser.");
    }

    const sourceSize = Math.min(image.naturalWidth, image.naturalHeight);
    const sourceX = (image.naturalWidth - sourceSize) / 2;
    const sourceY = (image.naturalHeight - sourceSize) / 2;
    context.drawImage(
      image,
      sourceX,
      sourceY,
      sourceSize,
      sourceSize,
      0,
      0,
      PROFILE_IMAGE_SIZE,
      PROFILE_IMAGE_SIZE,
    );

    const mimeType = file.type === "image/png" ? "image/png" : "image/jpeg";
    return {
      dataUrl: canvas.toDataURL(mimeType, 0.88),
      mimeType,
    };
  } finally {
    URL.revokeObjectURL(sourceUrl);
  }
}

function loadImage(sourceUrl) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("Unable to read the selected image."));
    image.src = sourceUrl;
  });
}

export function getDefaultProfileImage() {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
      <rect width="64" height="64" rx="32" fill="#dfe8df"/>
      <circle cx="32" cy="24" r="11" fill="#8a9b8a"/>
      <path d="M12 58c2-13 10-20 20-20s18 7 20 20" fill="#8a9b8a"/>
    </svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

export function initProfilePicturePicker({ previewId, inputId, messageId }) {
  const preview = document.getElementById(previewId);
  const input = document.getElementById(inputId);
  const message = document.getElementById(messageId);
  let selectedThumbnail = null;

  if (!preview || !input) {
    throw new Error("Profile picture controls are missing.");
  }

  preview.src = getDefaultProfileImage();
  input.accept = "image/jpeg,image/png";

  input.addEventListener("change", async () => {
    selectedThumbnail = null;
    if (message) message.textContent = "";

    const file = input.files?.[0];
    if (!file) return;

    try {
      selectedThumbnail = await createProfileThumbnail(file);
      preview.src = selectedThumbnail.dataUrl;
      if (message) message.textContent = "New 64 px thumbnail ready.";
    } catch (error) {
      input.value = "";
      if (message) message.textContent = error.message;
    }
  });

  return {
    setPreview(profilePicture) {
      preview.src = profilePicture
        ? `${profilePicture}${profilePicture.includes("?") ? "&" : "?"}v=${Date.now()}`
        : getDefaultProfileImage();
    },
    getSelectedThumbnail() {
      return selectedThumbnail;
    },
  };
}
