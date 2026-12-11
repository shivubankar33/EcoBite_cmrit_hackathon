import { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ImagePlus,
  ScanSearch,
  ShieldAlert,
  Sparkles,
  Upload,
} from 'lucide-react';
import {
  analyzeFoodImage,
  createFoodListing,
  fetchCarbonFactors,
  FOOD_CATEGORIES,
  QUANTITY_UNITS,
  updateFoodListing,
  uploadFoodImage,
} from '../../services/producerService';

function toLocalDateTimeInput(isoOrDate) {
  const date = isoOrDate ? new Date(isoOrDate) : new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function defaultFormValues(initialListing = null) {
  if (initialListing) {
    return {
      food_name: initialListing.food_name || '',
      category: initialListing.category || 'bakery',
      description: initialListing.description || '',
      image_url: initialListing.image_url || '',
      original_price: String(initialListing.original_price ?? ''),
      discounted_price: String(initialListing.discounted_price ?? ''),
      available_quantity: String(initialListing.available_quantity ?? ''),
      quantity_unit: initialListing.quantity_unit || 'box',
      unit_weight_kg: String(initialListing.unit_weight_kg ?? ''),
      carbon_factor_key: initialListing.carbon_factor_key || '',
      pickup_start: toLocalDateTimeInput(initialListing.pickup_start),
      pickup_end: toLocalDateTimeInput(initialListing.pickup_end),
      expiry_datetime: toLocalDateTimeInput(initialListing.expiry_datetime),
    };
  }

  const now = Date.now();
  return {
    food_name: '',
    category: 'bakery',
    description: '',
    image_url: '',
    original_price: '',
    discounted_price: '',
    available_quantity: '3',
    quantity_unit: 'box',
    unit_weight_kg: '',
    carbon_factor_key: '',
    pickup_start: toLocalDateTimeInput(new Date(now + 60 * 60 * 1000)),
    pickup_end: toLocalDateTimeInput(new Date(now + 3 * 60 * 60 * 1000)),
    expiry_datetime: toLocalDateTimeInput(new Date(now + 6 * 60 * 60 * 1000)),
  };
}

export default function FoodListingForm({
  initialListing = null,
  onSuccess,
  onCancel,
}) {
  const isEditing = Boolean(initialListing?.id);
  const [form, setForm] = useState(() => defaultFormValues(initialListing));
  const [selectedFile, setSelectedFile] = useState(null);
  const [localPreviewUrl, setLocalPreviewUrl] = useState('');
  const [uploadingImage, setUploadingImage] = useState(false);
  const [analyzingFood, setAnalyzingFood] = useState(false);
  const [aiResult, setAiResult] = useState(null);
  const [showAnnotatedPreview, setShowAnnotatedPreview] = useState(true);
  const [uploadMeta, setUploadMeta] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [carbonFactorCatalog, setCarbonFactorCatalog] = useState(null);
  const [carbonFactorError, setCarbonFactorError] = useState('');

  useEffect(() => {
    let active = true;
    fetchCarbonFactors()
      .then((catalog) => {
        if (active) setCarbonFactorCatalog(catalog);
      })
      .catch((err) => {
        if (active) setCarbonFactorError(err.message || 'Unable to load documented food factors.');
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setForm(defaultFormValues(initialListing));
    setSelectedFile(null);
    setLocalPreviewUrl('');
    setAiResult(null);
    setFieldErrors({});
    setError('');
  }, [initialListing]);

  useEffect(() => {
    return () => {
      if (localPreviewUrl) {
        URL.revokeObjectURL(localPreviewUrl);
      }
    };
  }, [localPreviewUrl]);

  const handleImageFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (localPreviewUrl) {
      URL.revokeObjectURL(localPreviewUrl);
    }
    setSelectedFile(file);
    setLocalPreviewUrl(URL.createObjectURL(file));
    setAiResult(null);
    setError('');
    setUploadingImage(true);
    setAnalyzingFood(!isEditing);
    setUploadMeta('');
    try {
      if (!isEditing) {
        const analysis = await analyzeFoodImage(file);
        setAiResult(analysis);
        setShowAnnotatedPreview(true);
        setUploadMeta(`Analyzed edible food & stored (${analysis.storage_backend})`);
        setForm((prev) => ({
          ...prev,
          image_url: analysis.original_image_url || prev.image_url,
          food_name: analysis.suggested_draft?.food_name || prev.food_name,
          category: analysis.suggested_draft?.category || prev.category,
          description: analysis.suggested_draft?.description || prev.description,
        }));
      } else {
        const uploaded = await uploadFoodImage(file);
        setForm((prev) => ({ ...prev, image_url: uploaded.image_url }));
        setUploadMeta(`Uploaded to ${uploaded.storage_backend} storage`);
      }
    } catch (err) {
      if (!isEditing) {
        try {
          const uploaded = await uploadFoodImage(file);
          setForm((prev) => ({ ...prev, image_url: uploaded.image_url }));
          setUploadMeta(`Uploaded to ${uploaded.storage_backend} storage`);
        } catch (uploadErr) {
          setError(uploadErr.message || 'Image upload failed.');
        }
      } else {
        setError(err.message || 'Image upload failed.');
      }
    } finally {
      setUploadingImage(false);
      setAnalyzingFood(false);
    }
  };

  const handleAnalyzeFood = async () => {
    if (!selectedFile) {
      setError('Please upload a food image first before clicking Analyze Food.');
      return;
    }

    setError('');
    setFieldErrors({});
    setAnalyzingFood(true);
    try {
      const analysis = await analyzeFoodImage(selectedFile);
      setAiResult(analysis);
      setShowAnnotatedPreview(true);
      setUploadMeta(`Analyzed & stored (${analysis.storage_backend})`);

      setForm((prev) => ({
        ...prev,
        image_url: analysis.original_image_url || prev.image_url,
        food_name: analysis.suggested_draft?.food_name || prev.food_name,
        category: analysis.suggested_draft?.category || prev.category,
        description: analysis.suggested_draft?.description || prev.description,
      }));
    } catch (err) {
      setError(
        err.message || 'Food analysis failed. You can still complete the listing fields manually.'
      );
    } finally {
      setAnalyzingFood(false);
    }
  };

  const applyDetectionToForm = (detection) => {
    setForm((prev) => ({
      ...prev,
      food_name: detection.food_name,
      category: detection.category_key,
    }));
  };

  const validateFields = (targetStatus) => {
    const errors = {};
    if (form.food_name.trim().length < 2) {
      errors.food_name = 'Food name must be at least 2 characters.';
    }
    const orig = Number(form.original_price);
    const disc = Number(form.discounted_price);
    const qty = Number(form.available_quantity);

    if (Number.isNaN(orig) || orig < 0 || form.original_price === '') {
      errors.original_price = 'Original price cannot be negative.';
    }
    if (Number.isNaN(disc) || disc < 0 || form.discounted_price === '') {
      errors.discounted_price = 'Discounted price cannot be negative.';
    }
    if (!Number.isNaN(orig) && !Number.isNaN(disc) && disc > orig) {
      errors.discounted_price = 'Discounted price cannot exceed original price.';
    }
    if (Number.isNaN(qty) || qty < 0 || form.available_quantity === '') {
      errors.available_quantity = 'Available quantity cannot be negative.';
    } else if (targetStatus === 'active' && qty <= 0) {
      errors.available_quantity = 'Available quantity must be greater than 0 to publish.';
    }

    const startMs = Date.parse(form.pickup_start);
    const endMs = Date.parse(form.pickup_end);
    const expMs = Date.parse(form.expiry_datetime);

    if (Number.isNaN(startMs)) errors.pickup_start = 'Select a valid pickup start time.';
    if (Number.isNaN(endMs)) errors.pickup_end = 'Select a valid pickup end time.';
    if (Number.isNaN(expMs)) errors.expiry_datetime = 'Select a valid expiry date and time.';

    if (!Number.isNaN(startMs) && !Number.isNaN(endMs) && endMs <= startMs) {
      errors.pickup_end = 'Pickup end time must be after pickup start time.';
    }
    if (!Number.isNaN(endMs) && !Number.isNaN(expMs) && endMs > expMs) {
      errors.pickup_end = 'Pickup window cannot end after the food expiry time.';
    }
    if (targetStatus === 'active' && !Number.isNaN(expMs) && expMs <= Date.now()) {
      errors.expiry_datetime = 'Cannot publish an expired food listing.';
    }
    if (targetStatus === 'active' && !Number.isNaN(endMs) && endMs <= Date.now()) {
      errors.pickup_end = 'Pickup end time must be in the future to publish.';
    }

    return errors;
  };

  const buildPayload = (statusOverride) => {
    const payload = {
      food_name: form.food_name.trim(),
      category: form.category,
      description: form.description.trim() || null,
      image_url: form.image_url.trim() || null,
      original_price: Number(form.original_price).toFixed(2),
      discounted_price: Number(form.discounted_price).toFixed(2),
      available_quantity: Number(form.available_quantity).toFixed(2),
      quantity_unit: form.quantity_unit.trim(),
      unit_weight_kg: form.unit_weight_kg ? Number(form.unit_weight_kg).toFixed(4) : null,
      carbon_factor_key: form.carbon_factor_key || null,
      expiry_datetime: new Date(form.expiry_datetime).toISOString(),
      pickup_start: new Date(form.pickup_start).toISOString(),
      pickup_end: new Date(form.pickup_end).toISOString(),
    };
    if (statusOverride) {
      payload.status = statusOverride;
    }
    return payload;
  };

  const handleSubmit = async (targetStatus) => {
    setError('');
    const errors = validateFields(targetStatus);
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const payload = buildPayload(targetStatus);
      const saved = isEditing
        ? await updateFoodListing(initialListing.id, payload)
        : await createFoodListing(payload);

      if (!isEditing) {
        setForm(defaultFormValues(null));
        setSelectedFile(null);
        setLocalPreviewUrl('');
        setAiResult(null);
        setUploadMeta('');
      }
      const actionType = isEditing
        ? 'updated'
        : targetStatus === 'draft'
          ? aiResult
            ? 'ai_draft'
            : 'drafted'
          : 'published';
      onSuccess?.(saved, actionType);
    } catch (err) {
      setFieldErrors(err.fieldErrors || {});
      setError(err.message || 'Could not save food listing.');
    } finally {
      setSubmitting(false);
    }
  };

  const origNum = Number(form.original_price);
  const discNum = Number(form.discounted_price);
  const liveDiscount =
    !Number.isNaN(origNum) && !Number.isNaN(discNum) && origNum > 0 && discNum <= origNum
      ? Math.round(((origNum - discNum) / origNum) * 100)
      : null;

  const activePreviewUrl =
    (aiResult && showAnnotatedPreview ? aiResult.image_url : null) ||
    form.image_url ||
    localPreviewUrl;

  return (
    <div className="flex flex-col gap-gutter-md">
      {error && (
        <div
          role="alert"
          className="flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {/* Image Upload + OpenCV/YOLO Analyze Food Card */}
      <div className="rounded-xl p-gutter-md bg-light-surface-container-low border border-dashed border-light-outline-variant flex flex-col gap-gutter-md">
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-gutter-md">
          <div className="w-40 h-32 rounded-lg overflow-hidden bg-light-surface-container-lowest border border-light-outline-variant/50 flex items-center justify-center shrink-0">
            {activePreviewUrl ? (
              <img
                src={activePreviewUrl}
                alt={form.food_name || 'Surplus food preview'}
                className="w-full h-full object-cover"
              />
            ) : (
              <ImagePlus className="w-8 h-8 text-light-outline" aria-hidden="true" />
            )}
          </div>

          <div className="flex-1 flex flex-col gap-gutter-xs w-full">
            <div className="flex flex-wrap items-center gap-gutter-sm">
              <label className="inline-flex items-center gap-gutter-xs px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md cursor-pointer hover:bg-light-primary-container transition-colors">
                <Upload className="w-4 h-4" aria-hidden="true" />
                <span>{uploadingImage ? 'Uploading…' : 'Upload Food Photo'}</span>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={handleImageFileChange}
                  disabled={uploadingImage || analyzingFood}
                  className="sr-only"
                />
              </label>

              {!isEditing && (
                <button
                  type="button"
                  onClick={handleAnalyzeFood}
                  disabled={!selectedFile || analyzingFood || uploadingImage}
                  className="inline-flex items-center gap-gutter-xs px-gutter-md py-2 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md hover:opacity-90 disabled:opacity-50 transition-opacity"
                >
                  <ScanSearch className="w-4 h-4" aria-hidden="true" />
                  <span>{analyzingFood ? 'Analyzing with AI…' : 'Analyze Food'}</span>
                </button>
              )}

              {aiResult && (
                <button
                  type="button"
                  onClick={() => setShowAnnotatedPreview((prev) => !prev)}
                  className="px-3 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-sm text-light-primary"
                >
                  {showAnnotatedPreview ? 'Show Original Photo' : 'Show Bounding Boxes'}
                </button>
              )}
            </div>

            {uploadMeta && (
              <span className="inline-flex items-center gap-1 font-body text-body-sm text-light-secondary">
                <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                {uploadMeta}
              </span>
            )}

            <input
              type="url"
              name="image_url"
              value={form.image_url}
              onChange={(e) => setForm({ ...form, image_url: e.target.value })}
              placeholder="Or paste cloud image URL (https://...)"
              className="w-full px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
            />
            {fieldErrors.image_url && (
              <p className="font-body text-body-sm text-light-error">{fieldErrors.image_url}</p>
            )}
          </div>
        </div>

        {/* AI Detection Results Panel */}
        {aiResult && (
          <div className="rounded-lg p-gutter-md bg-light-surface-container-lowest border border-light-secondary/40 flex flex-col gap-gutter-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-gutter-xs">
                <Sparkles className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                <h3 className="font-headline text-title-md text-light-on-surface">
                  AI Food Recognition Results
                </h3>
              </div>
              <span className="font-mono text-mono-sm text-light-on-surface-variant">
                {aiResult.model_info?.name}
              </span>
            </div>

            <p className="font-body text-body-sm text-light-on-surface-variant">
              {aiResult.message}
            </p>

            {aiResult.detections.length > 0 ? (
              <div className="flex flex-wrap gap-gutter-xs">
                {aiResult.detections.map((det, idx) => (
                  <button
                    key={`${det.food_name}-${idx}`}
                    type="button"
                    onClick={() => applyDetectionToForm(det)}
                    className="inline-flex items-center gap-gutter-xs px-3 py-1.5 rounded-full bg-light-secondary-container/60 text-light-on-secondary-container border border-light-secondary/30 font-body text-label-md hover:bg-light-secondary-container transition-colors"
                    title="Click to populate Food Name and Category"
                  >
                    <span>{det.food_name}</span>
                    <span className="font-mono text-mono-sm">
                      {Math.round(det.confidence * 100)}%
                    </span>
                    <span className="text-body-sm opacity-80">· {det.category}</span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="font-body text-body-sm text-warning">
                No food items matched the confidence threshold. Please enter the food name and
                category below.
              </p>
            )}

            <div className="flex items-start gap-gutter-xs pt-1 text-light-on-surface-variant font-body text-body-sm">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-warning" aria-hidden="true" />
              <span>{aiResult.model_info?.safety_notice}</span>
            </div>
          </div>
        )}
      </div>

      {/* Name & Category (editable to correct AI detections) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="food-name" className="font-body text-label-md text-light-on-surface">
            Food Name {aiResult ? '(Review / Correct)' : ''}
          </label>
          <input
            id="food-name"
            name="food_name"
            type="text"
            value={form.food_name}
            onChange={(e) => setForm({ ...form, food_name: e.target.value })}
            placeholder="Artisan Bakery Deal Box"
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
          />
          {fieldErrors.food_name && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.food_name}</p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="food-category" className="font-body text-label-md text-light-on-surface">
            Food Category {aiResult ? '(Review / Correct)' : ''}
          </label>
          <select
            id="food-category"
            name="category"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
          >
            {FOOD_CATEGORIES.map((cat) => (
              <option key={cat.value} value={cat.value}>
                {cat.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="unit-weight-kg" className="font-body text-label-md text-light-on-surface">
            Food weight per unit (kg, optional)
          </label>
          <input
            id="unit-weight-kg"
            name="unit_weight_kg"
            type="number"
            min="0.0001"
            step="0.0001"
            value={form.unit_weight_kg}
            onChange={(e) => setForm({ ...form, unit_weight_kg: e.target.value })}
            placeholder="Measured net food weight"
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
          />
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Enter a measured average for boxes, packs, portions, trays, or other non-weight units.
          </p>
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="carbon-factor" className="font-body text-label-md text-light-on-surface">
            Documented food type for estimate (optional)
          </label>
          <select
            id="carbon-factor"
            name="carbon_factor_key"
            value={form.carbon_factor_key}
            onChange={(e) => setForm({ ...form, carbon_factor_key: e.target.value })}
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
          >
            <option value="">No suitable match — omit CO₂e estimate</option>
            {(carbonFactorCatalog?.factors || []).map((factor) => (
              <option key={factor.key} value={factor.key}>
                {factor.label} — {factor.factor_kg_co2e_per_kg} {factor.unit}
              </option>
            ))}
          </select>
          {carbonFactorError ? (
            <p role="alert" className="font-body text-body-sm text-light-error">
              {carbonFactorError}
            </p>
          ) : (
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Select the closest documented food type. Mixed meals use this as a proxy; estimates
              require both a factor and known food mass.
            </p>
          )}
        </div>
      </div>

      {/* Description */}
      <div className="flex flex-col gap-gutter-xs">
        <label htmlFor="food-description" className="font-body text-label-md text-light-on-surface">
          Description
        </label>
        <textarea
          id="food-description"
          name="description"
          rows={2}
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          placeholder="Assorted sourdough loaves, butter croissants, and cardamom buns."
          className="px-3.5 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
        />
      </div>

      {/* Pricing & Inventory */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-gutter-md">
        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="original-price" className="font-body text-label-md text-light-on-surface">
            Original Price (₹)
          </label>
          <input
            id="original-price"
            name="original_price"
            type="number"
            min="0"
            step="0.01"
            value={form.original_price}
            onChange={(e) => setForm({ ...form, original_price: e.target.value })}
            placeholder="330.00"
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
          />
          {fieldErrors.original_price && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.original_price}</p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="discounted-price" className="font-body text-label-md text-light-on-surface">
            Discounted Price (₹)
            {liveDiscount !== null && (
              <span className="ml-1.5 text-light-secondary font-mono text-body-sm">
                (-{liveDiscount}%)
              </span>
            )}
          </label>
          <input
            id="discounted-price"
            name="discounted_price"
            type="number"
            min="0"
            step="0.01"
            value={form.discounted_price}
            onChange={(e) => setForm({ ...form, discounted_price: e.target.value })}
            placeholder="149.00"
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
          />
          {fieldErrors.discounted_price && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.discounted_price}</p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="available-qty" className="font-body text-label-md text-light-on-surface">
            Available Qty
          </label>
          <input
            id="available-qty"
            name="available_quantity"
            type="number"
            min="0"
            step="0.5"
            value={form.available_quantity}
            onChange={(e) => setForm({ ...form, available_quantity: e.target.value })}
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
          />
          {fieldErrors.available_quantity && (
            <p className="font-body text-body-sm text-light-error">
              {fieldErrors.available_quantity}
            </p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="quantity-unit" className="font-body text-label-md text-light-on-surface">
            Unit
          </label>
          <select
            id="quantity-unit"
            name="quantity_unit"
            value={form.quantity_unit}
            onChange={(e) => setForm({ ...form, quantity_unit: e.target.value })}
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
          >
            {QUANTITY_UNITS.map((unit) => (
              <option key={unit} value={unit}>
                {unit}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Pickup & Expiry Windows */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="pickup-start" className="font-body text-label-md text-light-on-surface">
            Pickup Start Time
          </label>
          <input
            id="pickup-start"
            name="pickup_start"
            type="datetime-local"
            value={form.pickup_start}
            onChange={(e) => setForm({ ...form, pickup_start: e.target.value })}
            className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
          />
          {fieldErrors.pickup_start && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.pickup_start}</p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="pickup-end" className="font-body text-label-md text-light-on-surface">
            Pickup End Time
          </label>
          <input
            id="pickup-end"
            name="pickup_end"
            type="datetime-local"
            value={form.pickup_end}
            onChange={(e) => setForm({ ...form, pickup_end: e.target.value })}
            className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
          />
          {fieldErrors.pickup_end && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.pickup_end}</p>
          )}
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <label htmlFor="expiry-datetime" className="font-body text-label-md text-light-on-surface">
            Expiry Date &amp; Time
          </label>
          <input
            id="expiry-datetime"
            name="expiry_datetime"
            type="datetime-local"
            value={form.expiry_datetime}
            onChange={(e) => setForm({ ...form, expiry_datetime: e.target.value })}
            className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
          />
          {fieldErrors.expiry_datetime && (
            <p className="font-body text-body-sm text-light-error">{fieldErrors.expiry_datetime}</p>
          )}
        </div>
      </div>

      {/* Actions: AI results require producer draft creation & approval before publishing */}
      <div className="flex flex-wrap items-center gap-gutter-sm pt-gutter-xs">
        {!isEditing && aiResult ? (
          <button
            type="button"
            disabled={submitting || uploadingImage || analyzingFood}
            onClick={() => handleSubmit('draft')}
            className="inline-flex items-center justify-center gap-gutter-xs px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
          >
            <Sparkles className="w-4 h-4" aria-hidden="true" />
            <span>{submitting ? 'Creating Draft…' : 'Create Draft from AI Results'}</span>
          </button>
        ) : (
          <button
            type="button"
            disabled={submitting || uploadingImage || analyzingFood}
            onClick={() => handleSubmit('active')}
            className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
          >
            {submitting
              ? 'Saving…'
              : isEditing
                ? 'Save Changes & Publish'
                : 'Publish Food Listing'}
          </button>
        )}

        {!isEditing && !aiResult && (
          <button
            type="button"
            disabled={submitting || uploadingImage || analyzingFood}
            onClick={() => handleSubmit('draft')}
            className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-surface-container-low text-light-primary border border-light-outline-variant font-body text-label-lg hover:bg-light-surface-container disabled:opacity-60 transition-colors"
          >
            Save Draft
          </button>
        )}

        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center justify-center px-gutter-md py-2.5 rounded-full text-light-on-surface-variant hover:text-light-on-surface font-body text-label-lg"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}
