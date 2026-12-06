from django import forms

from items.forms import check_size
from lostandfound.forms import BootstrapFormMixin

from .models import Claim


class ClaimForm(BootstrapFormMixin, forms.ModelForm):
    reason = forms.CharField(
        label="Why is this yours?",
        min_length=10,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    proof_details = forms.CharField(
        label="Verification: describe contents, marks, serial number, where you lost it",
        required=False,
        min_length=10,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    proof_file = forms.FileField(
        label="Or upload proof (photo, receipt, PDF; max 5 MB)",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/*,application/pdf"}),
    )
    confirm = forms.BooleanField(
        label="I confirm this item is mine and I will show my student/staff ID at the security desk.",
    )

    class Meta:
        model = Claim
        fields = ["reason", "proof_details", "proof_file"]

    def clean_proof_file(self):
        return check_size(self.cleaned_data.get("proof_file"))

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("proof_details") and not cleaned.get("proof_file") and "proof_details" not in self.errors:
            raise forms.ValidationError("Answer the verification question or upload a proof file.")
        return cleaned
