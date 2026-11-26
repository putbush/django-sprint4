from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models.aggregates import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, UserProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def filter_by_pub_date_and_published(queryset):
    """Filters a queryset of posts by publication date and published status."""
    return queryset.filter(
        pub_date__lte=timezone.now(),
        is_published=True,
        category__is_published=True,
    )


def paginate_posts(request, posts):
    return Paginator(posts, 10).get_page(request.GET.get('page'))


def index(request):
    posts = filter_by_pub_date_and_published(
        Post.objects.select_related('author', 'category', 'location').annotate(
            comment_count=Count('comments')
        )
    ).order_by('-pub_date')

    page_obj = paginate_posts(request, posts)
    context = {'page_obj': page_obj}

    return render(
        request,
        'blog/index.html',
        context,
    )


def post_detail(request, id):
    posts = Post.objects.select_related('author', 'category', 'location')
    comments = (
        Comment.objects.filter(post_id=id)
        .select_related('author', 'post')
        .order_by('created_at')
    )

    post = get_object_or_404(posts, pk=id)

    if request.user != post.author:
        post = get_object_or_404(
            filter_by_pub_date_and_published(posts), pk=id
        )

    form = CommentForm(request.POST or None)

    context = {'post': post, 'comments': comments, 'form': form}

    return render(request, 'blog/detail.html', context)


@login_required
def create_post(request):
    form = PostForm(
        request.POST or None,
        request.FILES or None,
    )

    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()

        return redirect('blog:profile', username=request.user.username)

    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, id):
    post = get_object_or_404(Post, pk=id)

    if request.user != post.author:
        return redirect('blog:post_detail', id=post.pk)

    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post,
    )

    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post.pk)

    return render(request, 'blog/create.html', {'form': form, 'post': post})


@login_required
def delete_post(request, id):
    post = get_object_or_404(Post, pk=id)
    if request.user != post.author:
        return redirect('blog:post_detail', id=post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    return render(request, 'blog/create.html', {'post': post})


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )

    posts = filter_by_pub_date_and_published(
        Post.objects.filter(category=category).select_related(
            'author', 'category', 'location'
        ).annotate(comment_count=Count('comments'))
    )

    page_obj = paginate_posts(request, posts.order_by('-pub_date'))

    return render(
        request,
        'blog/category.html',
        {'page_obj': page_obj, 'category': category},
    )


def user_profile(request, username):
    profile = get_object_or_404(User, username=username)
    posts = (
        Post.objects.filter(author=profile)
        .select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )

    if request.user != profile:
        posts = filter_by_pub_date_and_published(posts)
    page_obj = paginate_posts(request, posts)

    context = {'profile': profile, 'page_obj': page_obj}

    return render(
        request,
        'blog/profile.html',
        context,
    )


@login_required
def edit_profile(request, username):
    profile = get_object_or_404(User, username=username)

    if request.user != profile:
        return redirect('blog:profile', username=profile.username)

    form = UserProfileForm(
        request.POST or None,
        instance=profile,
    )

    context = {
        'form': form,
    }

    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:profile', username=profile.username)

    return render(
        request,
        'blog/user.html',
        context,
    )


@login_required
def add_comment(request, id):
    post = get_object_or_404(Post, pk=id)

    form = CommentForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()

    return redirect('blog:post_detail', id=post.pk)


@login_required
def edit_comment(request, id, comment_id):
    post = get_object_or_404(Post, pk=id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=id)

    if request.user != comment.author:
        return redirect('blog:post_detail', id=post.pk)

    form = CommentForm(
        request.POST or None,
        instance=comment,
    )

    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post.pk)

    return render(
        request,
        'blog/comment.html',
        {'form': form, 'post': post, 'comment': comment},
    )


@login_required
def delete_comment(request, id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=id)

    if request.user != comment.author:
        return redirect('blog:post_detail', id=id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=id)

    return render(request, 'blog/comment.html', {'comment': comment})
