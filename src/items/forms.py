from django import forms

from lostandfound.forms import BootstrapFormMixin

from .models import Item

MAX_PHOTO_BYTES = 5 * 1024 * 1024


class ItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Item
        fields = ["title", "description", "found_location", "photo"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > MAX_PHOTO_BYTES:
            raise forms.ValidationError("Photo must be 5 MB or smaller.")
        return photo

