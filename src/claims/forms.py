from django import forms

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
        label="Proof of ownership (contents, marks, serial number, where you lost it)",
        min_length=10,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    confirm = forms.BooleanField(
        label="I confirm this item is mine and I will show my student/staff ID at handover.",
    )

    class Meta:
        model = Claim
        fields = ["reason", "proof_details"]
