"""Checks and cleaning up for files people send."""
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

PHOTO_NAMES = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
PHOTO_KINDS = {'JPEG', 'MPO', 'PNG', 'WEBP', 'GIF'}      # MPO is what some phones save as .jpg
MAX_PHOTO = 5 * 1024 * 1024


def check_photo(file):
    """
    A photo has a photo's name and really is one inside.

    The browser's content type proves nothing, it is typed by whoever sends the
    file. Photos are served straight from disk, so a web page saved here would
    run as part of this site.
    """
    if not isinstance(file, UploadedFile):      # nothing new was sent
        return file
    if file.size > MAX_PHOTO:
        raise ValidationError(f'"{file.name}" is over 5 MB.')
    refused = ValidationError(f'"{file.name}" is not an image.')
    if Path(file.name).suffix.lower() not in PHOTO_NAMES:
        raise refused
    try:
        opened = forms.ImageField().clean(file)
    except ValidationError:
        raise refused
    if opened.image.format not in PHOTO_KINDS:
        raise refused
    return file


def stored_name(instance, field, update_fields=None):
    """The file a row has on disk now, read before the row is saved."""
    if not instance.pk or (update_fields is not None and field not in update_fields):
        return ''
    return type(instance)._base_manager.filter(pk=instance.pk).values_list(field, flat=True).first() or ''


def drop_if_replaced(instance, field, before):
    """Call after the save: a file nobody points at any more should not stay on disk."""
    now = getattr(instance, field)
    if before and before != (now.name or ''):
        store = now.storage
        transaction.on_commit(lambda: store.delete(before), robust=True)
