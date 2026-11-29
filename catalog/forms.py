import re

from django import forms

from .models import Product


FORBIDDEN_WORDS = (
    "казино", "криптовалюта", "крипта", "биржа", "дешево",
    "бесплатно", "обман", "полиция", "радар",
)
FORBIDDEN_PATTERN = re.compile(r"\b(?:" + "|".join(FORBIDDEN_WORDS) + r")\b")


def validate_product_text(value):
    match = FORBIDDEN_PATTERN.search((value or "").casefold())
    if match:
        raise forms.ValidationError(
            "Запрещённое слово: %(word)s.", params={"word": match.group()}
        )
    return value


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "description", "image", "category", "price")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css_class

    def clean_name(self):
        return validate_product_text(self.cleaned_data["name"])

    def clean_description(self):
        return validate_product_text(self.cleaned_data["description"])

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("Цена не может быть отрицательной.")
        return price
