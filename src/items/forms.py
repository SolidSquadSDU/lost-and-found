from django import forms

from lostandfound.forms import BootstrapFormMixin

from .models import Item

MAX_PHOTO_BYTES = 5 * 1024 * 1024


def check_size(upload):
    if upload and upload.size > MAX_PHOTO_BYTES:
        raise forms.ValidationError("File must be 5 MB or smaller.")
    return upload


class ItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Item
        fields = [
            "kind", "category", "title", "description", "building", "found_location",
            "occurred_at", "photo", "photo2", "photo3", "held_by_security",
        ]
        labels = {
            "kind": "I want to report a",
            "found_location": "Room / floor / exact place",
            "occurred_at": "When was it lost or found?",
            "photo": "Photo 1",
            "photo2": "Photo 2",
            "photo3": "Photo 3",
            "held_by_security": "I left the found item at the campus security desk",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "occurred_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "photo2": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "photo3": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_photo(self):
        return check_size(self.cleaned_data.get("photo"))

    def clean_photo2(self):
        return check_size(self.cleaned_data.get("photo2"))

    def clean_photo3(self):
        return check_size(self.cleaned_data.get("photo3"))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("kind") == Item.Kind.LOST:
            cleaned["held_by_security"] = False
        return cleaned
