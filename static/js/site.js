"use strict";

const menuButton = document.querySelector(".nav-toggle");
const navigation = document.querySelector("#primary-nav");

if (menuButton && navigation) {
  menuButton.addEventListener("click", () => {
    const isExpanded = menuButton.getAttribute("aria-expanded") === "true";
    menuButton.setAttribute("aria-expanded", String(!isExpanded));
    navigation.classList.toggle("is-open", !isExpanded);
  });
}

const imageForm = document.querySelector("#image-generation-form");

if (imageForm) {
  const operationField = imageForm.querySelector("#id_operation");
  const modelField = imageForm.querySelector("#id_model_id");
  const imageField = imageForm.querySelector("#id_source_image");
  const imageWrapper = imageForm.querySelector("#source-image-field");
  const sizeField = imageForm.querySelector("#id_size");
  const qualityField = imageForm.querySelector("#id_quality");
  const modelOptions = JSON.parse(
    document.querySelector("#image-model-options").textContent,
  );

  const updateOperation = () => {
    const isEdit = operationField.value === "image-to-image";
    imageWrapper.hidden = !isEdit;
    imageField.required = isEdit;
    imageForm.action = isEdit
      ? imageForm.dataset.editAction
      : imageForm.dataset.generationAction;
  };

  const updateModelOptions = () => {
    const selected = modelOptions[modelField.value];
    [
      [sizeField, selected?.sizes || []],
      [qualityField, selected?.qualities || []],
    ].forEach(([field, values]) => {
      const currentValue = field.value;
      field.replaceChildren(new Option("پیش‌فرض مدل", ""));
      values.forEach((value) => field.add(new Option(value, value)));
      if (values.includes(currentValue)) {
        field.value = currentValue;
      }
    });
  };

  operationField.addEventListener("change", updateOperation);
  modelField.addEventListener("change", updateModelOptions);
  updateOperation();
  updateModelOptions();
}
