from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.utils.text import slugify
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django.contrib.auth import get_user_model

from post.models import Post
from unidecode import unidecode
from datetime import datetime

import xml.etree.ElementTree as ET
import random


class Command(BaseCommand):
    help = "Добавление постов из XML"
    user = None
    

    def handle(self, *args, **kwargs):
        self.skipped_posts = 0
        self.added_posts = 0

        # get the path to the XML file    
        xml_path = getattr(settings, "BLOG_XML_PATH", None)
        if not xml_path:
            raise CommandError('BLOG_XML_PATH is not configured in the settings.py')     

        self.user = get_user_model().objects.first()
        if not self.user:
            raise CommandError("No users found in database")

        try:
            with open(xml_path, mode='rb') as xml_file:

                posts_item = None
                batch = []
                for event, item in ET.iterparse(xml_file, events=("start", "end")):
                    if posts_item is None and item.tag == "posts" and event == "start":
                        posts_item = item
                    elif event == "end" and item.tag == "post":
                        if not self._add_to_batch(item, batch):
                            self.skipped_posts += 1
                        if len(batch) == 300:
                            self._save_batch_to_db(batch)
                            batch.clear()
                        item.clear()   
                        posts_item.remove(item)

                if batch:
                    self._save_batch_to_db(batch)
                    if len(batch):
                        batch.clear()

                self.stdout.write(self.style.WARNING(f"Skipped posts: {self.skipped_posts}"))
                self.stdout.write(self.style.SUCCESS(f"Added posts: {self.added_posts}"))

        except FileNotFoundError:
            raise CommandError('File not found')
        except IsADirectoryError:
            raise CommandError(f'The path {xml_path} is a directory')
        except ET.ParseError as pe:
            raise CommandError(f'Invalid XML: {pe}')
        except OSError as e:
            raise CommandError(f'Unexpected error: {e}')

    def _add_to_batch(self, item, batch: list):
        post = Post()

        post.title = item.findtext("title")
        if post.title is None:
            return None

        post.slug = slugify(unidecode(post.title))

        post.body = item.findtext("body")
        if post.body is None:
            return None
        
        post.status = Post.Status.PUBLISHED if random.random() > 0.05\
              else Post.Status.DRAFT
        post.author = self.user

        try:
            publish = item.findtext("created")
            if publish is None:
                return None
            post.publish = timezone.make_aware(
                datetime.strptime(publish, "%Y-%m-%d %H:%M:%S"),
                timezone.get_current_timezone()
            )
        except ValueError as err:
            return None

        batch.append(post)
        return True

    def _exclude_existing_posts(self, batch: list):

        # build query to get an existing posts keys
        query = Q()
        for item in batch:
            query |= Q(slug = item.slug, publish = item.publish)

        # get existing posts keys
        existing_posts_keys = set(
            Post.objects.filter(query)\
                .values_list('slug', 'publish')
        )

        # remove existing posts from batch
        initial_len = len(batch)
        batch = [item for item in batch 
                 if (item.slug, item.publish) not in existing_posts_keys]
        self.skipped_posts += initial_len - len(batch)

        return batch

    def _save_batch_to_db(self, batch: list):
        batch = self._exclude_existing_posts(batch)
        if not batch:
            return None
        with transaction.atomic():
            Post.objects.bulk_create(batch)
            self.added_posts += len(batch)
        return True
        
        

