import json
import urllib.parse
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db import models
from .forms import UserRegistrationForm, BlogPostForm
from .models import BlogPost
from google import genai

def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'core/landing.html')

def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'core/register.html', {'form': form})

@login_required
def dashboard_view(request):
    query = request.GET.get('q', '')
    filter_fav = request.GET.get('favourites', 'false') == 'true'
    
    posts = BlogPost.objects.filter(author=request.user)
    
    if query:
        posts = posts.filter(
            models.Q(title__icontains=query) | 
            models.Q(topic__icontains=query) | 
            models.Q(content__icontains=query) |
            models.Q(tags__icontains=query)
        )
    
    if filter_fav:
        posts = posts.filter(is_favourite=True)
        
    posts = posts.order_by('-created_at')
    return render(request, 'core/dashboard.html', {'posts': posts, 'query': query, 'filter_fav': filter_fav})

@login_required
def toggle_favourite(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id, author=request.user)
    post.is_favourite = not post.is_favourite
    post.save()
    return JsonResponse({'success': True, 'is_favourite': post.is_favourite})

@login_required
def generate_post_view(request):
    if request.method == 'GET':
        return render(request, 'core/generate.html')
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            topic = data.get('topic', '')
            tone = data.get('tone', 'Professional')
            
            client = genai.Client(api_key="AIzaSyB6DUcV6j-OxO5Lj-VZ1uQO7oBQ-MV2kRs")
            
            prompt = f"""Write a comprehensive blog post about '{topic}' in a {tone} tone. 
Return the result strictly as a JSON object with the following keys:
- "content": The blog post formatted in HTML (using tags like <h2>, <h3>, <p>, <ul>).
- "summary": A short 2-3 sentence summary of the post.
- "tags": A comma-separated list of 3-5 SEO keywords.
- "image_query": 1-2 specific visual keywords (e.g., "artificial intelligence", "robot", "future technology") that best represent the post for an image search.
Do NOT wrap the JSON in markdown code blocks, return only the raw JSON."""
            
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            generated_text = response.text.strip()
            
            if generated_text.startswith("```json"):
                generated_text = generated_text[7:]
            elif generated_text.startswith("```"):
                generated_text = generated_text[3:]
            if generated_text.endswith("```"):
                generated_text = generated_text[:-3]
            generated_text = generated_text.strip()

            try:
                parsed_data = json.loads(generated_text)
                content = parsed_data.get("content", "")
                summary = parsed_data.get("summary", "A comprehensive guide on the topic.")
                tags_list = parsed_data.get("tags", topic).split(',')
                # Clean and deduplicate tags
                tags = ", ".join(sorted(list(set([t.strip() for t in tags_list]))))
                image_query = parsed_data.get("image_query", topic)
            except json.JSONDecodeError as e:
                print("JSON Decode Error:", str(e), generated_text)
                content = generated_text
                summary = "Generated blog post."
                tags = topic
                image_query = topic

            # Fix title redundancy
            clean_topic = topic.title()
            if clean_topic.lower().startswith("the "):
                title = f"Ultimate Guide to {clean_topic}"
            else:
                title = f"The Ultimate Guide to {clean_topic}"
            
            # Calculate reading time (avg 200 words per minute)
            word_count = len(content.split())
            reading_time = max(1, round(word_count / 200))
            
            # Calculate mock SEO score
            seo_score = min(100, 75 + len(topic) + 10)

            # Improved image generation URL
            # Use specific image_query keywords, URL encoded
            # Remove ',blog/all' as it often breaks loremflickr search
            raw_keyword = image_query.split(',')[0].strip() if image_query else ""
            image_keyword = urllib.parse.quote(raw_keyword or topic or "business")
            timestamp = int(time.time())
            cover_image_url = f"https://loremflickr.com/800/400/{image_keyword}?lock={timestamp}"

            post = BlogPost.objects.create(
                title=title,
                content=content,
                author=request.user,
                topic=topic,
                tone=tone,
                seo_score=seo_score,
                reading_time=reading_time,
                summary=summary,
                tags=tags,
                cover_image_url=cover_image_url
            )

            return JsonResponse({'success': True, 'post_id': post.id})
        except Exception as e:
            print("ERROR IN AI GENERATION:", str(e))
            return JsonResponse({'success': False, 'error': str(e)})

@login_required
def view_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id, author=request.user)
    return render(request, 'core/view_post.html', {'post': post})

@login_required
def export_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id, author=request.user)
    
    text_content = f"# {post.title}\n\n**Topic:** {post.topic}\n**Tone:** {post.tone}\n**Reading Time:** {post.reading_time} min\n**Tags:** {post.tags}\n\n## Summary\n{post.summary}\n\n## Content\n{post.content}"
    
    response = HttpResponse(text_content, content_type='text/plain')
    response['Content-Disposition'] = f'attachment; filename="blog_{post.id}.md"'
    return response

@login_required
def create_post_manual(request):
    if request.method == 'POST':
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('dashboard')
    else:
        form = BlogPostForm()
    return render(request, 'core/edit_post.html', {'form': form, 'title': 'Create New Post'})

@login_required
def edit_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id, author=request.user)
    if request.method == 'POST':
        form = BlogPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('view_post', post_id=post.id)
    else:
        form = BlogPostForm(instance=post)
    return render(request, 'core/edit_post.html', {'form': form, 'title': 'Edit Post', 'post': post})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id, author=request.user)
    if request.method == 'POST':
        post.delete()
        return redirect('dashboard')
    return render(request, 'core/delete_confirm.html', {'post': post})

@login_required
def save_post_content(request, post_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            post = get_object_or_404(BlogPost, id=post_id, author=request.user)
            post.content = data.get('content', post.content)
            post.title = data.get('title', post.title)
            post.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request'})
