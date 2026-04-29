from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import BlogPost
from unittest.mock import patch
import json

class BlogGenerationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password123')
        self.client = Client()
        self.client.login(username='testuser', password='password123')

    @patch('google.genai.Client')
    def test_generate_post_success(self, mock_genai):
        # Mock the Gemini response
        mock_response = mock_genai.return_value.models.generate_content.return_value
        mock_response.text = json.dumps({
            "content": "<h2>Test Post</h2><p>This is a test post.</p>",
            "summary": "A test summary.",
            "tags": "test, blog, ai",
            "image_query": "technology"
        })

        url = reverse('generate_post')
        data = {
            'topic': 'The Future of AI',
            'tone': 'Professional'
        }
        
        response = self.client.post(url, data=json.dumps(data), content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        
        # Verify the post was created correctly
        post = BlogPost.objects.first()
        self.assertEqual(post.topic, 'The Future of AI')
        self.assertEqual(post.title, 'Ultimate Guide to The Future Of Ai')
        self.assertIn('technology', post.cover_image_url)
        self.assertIn('ai, blog, test', post.tags) # Sorted in views
