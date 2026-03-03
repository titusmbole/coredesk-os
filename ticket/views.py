from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from functools import wraps
from .models import Ticket, Comment, Attachment, ActivityLog, Role, UserProfile
from .forms import TicketForm, CommentForm, AttachmentForm


def admin_required(view_func):
    """Decorator to check if user is admin"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not hasattr(request.user, 'profile') or not request.user.profile.is_admin:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('ticket_list')
        return view_func(request, *args, **kwargs)
    return wrapper


def log_activity(ticket, action, description):
    """Helper function to log ticket activities"""
    ActivityLog.objects.create(
        ticket=ticket,
        action=action,
        description=description
    )


@login_required
def ticket_list(request):
    """List all tickets"""
    tickets = Ticket.objects.all()
    return render(request, 'ticket/ticket_list.html', {'tickets': tickets})


@login_required
def ticket_detail(request, pk):
    """View a single ticket with comments, attachments, and activity"""
    ticket = get_object_or_404(Ticket, pk=pk)
    comments = ticket.comments.all()
    attachments = ticket.attachments.all()
    activities = ticket.activities.all()[:20]  # Last 20 activities
    
    comment_form = CommentForm()
    attachment_form = AttachmentForm()
    
    context = {
        'ticket': ticket,
        'comments': comments,
        'attachments': attachments,
        'activities': activities,
        'comment_form': comment_form,
        'attachment_form': attachment_form,
    }
    return render(request, 'ticket/ticket_detail.html', context)


@login_required
def ticket_create(request):
    """Create a new ticket"""
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save()
            log_activity(ticket, 'created', f'Ticket "{ticket.title}" was created by {request.user.username}')
            messages.success(request, 'Ticket created successfully!')
            return redirect('ticket_detail', pk=ticket.pk)
    else:
        form = TicketForm()
    return render(request, 'ticket/ticket_create.html', {'form': form})


@login_required
def ticket_update(request, pk):
    """Update an existing ticket"""
    ticket = get_object_or_404(Ticket, pk=pk)
    old_status = ticket.status
    old_priority = ticket.priority
    
    if request.method == 'POST':
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            updated_ticket = form.save()
            
            # Log status change
            if old_status != updated_ticket.status:
                log_activity(
                    ticket, 
                    'status_changed', 
                    f'Status changed from "{dict(Ticket.STATUS_CHOICES).get(old_status)}" to "{dict(Ticket.STATUS_CHOICES).get(updated_ticket.status)}" by {request.user.username}'
                )
            
            # Log priority change
            if old_priority != updated_ticket.priority:
                log_activity(
                    ticket,
                    'priority_changed',
                    f'Priority changed from "{dict(Ticket.PRIORITY_CHOICES).get(old_priority)}" to "{dict(Ticket.PRIORITY_CHOICES).get(updated_ticket.priority)}" by {request.user.username}'
                )
            
            # Log general update if no specific changes
            if old_status == updated_ticket.status and old_priority == updated_ticket.priority:
                log_activity(ticket, 'updated', f'Ticket details were updated by {request.user.username}')
            
            messages.success(request, 'Ticket updated successfully!')
            return redirect('ticket_detail', pk=ticket.pk)
    else:
        form = TicketForm(instance=ticket)
    return render(request, 'ticket/ticket_update.html', {'form': form, 'ticket': ticket})


@login_required
def ticket_delete(request, pk):
    """Delete a ticket"""
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.method == 'POST':
        ticket.delete()
        messages.success(request, 'Ticket deleted successfully!')
        return redirect('ticket_list')
    return render(request, 'ticket/ticket_confirm_delete.html', {'ticket': ticket})


@login_required
def add_comment(request, pk):
    """Add a comment to a ticket"""
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.ticket = ticket
            # Use logged-in user's name if author_name not provided
            if not comment.author_name or comment.author_name == 'Anonymous':
                comment.author_name = request.user.get_full_name() or request.user.username
            comment.save()
            log_activity(
                ticket,
                'comment_added',
                f'Comment added by {comment.author_name}'
            )
            messages.success(request, 'Comment added successfully!')
    return redirect('ticket_detail', pk=pk)


@login_required
def add_attachment(request, pk):
    """Add an attachment to a ticket"""
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.method == 'POST':
        form = AttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            attachment = form.save(commit=False)
            attachment.ticket = ticket
            attachment.save()
            log_activity(
                ticket,
                'attachment_added',
                f'Attachment "{attachment.filename}" was added by {request.user.username}'
            )
            messages.success(request, 'Attachment uploaded successfully!')
        else:
            messages.error(request, 'Error uploading attachment.')
    return redirect('ticket_detail', pk=pk)


@login_required
def delete_attachment(request, pk, attachment_id):
    """Delete an attachment from a ticket"""
    ticket = get_object_or_404(Ticket, pk=pk)
    attachment = get_object_or_404(Attachment, pk=attachment_id, ticket=ticket)
    
    if request.method == 'POST':
        filename = attachment.filename
        attachment.file.delete()  # Delete the actual file
        attachment.delete()
        log_activity(
            ticket,
            'attachment_removed',
            f'Attachment "{filename}" was removed by {request.user.username}'
        )
        messages.success(request, 'Attachment deleted successfully!')
    return redirect('ticket_detail', pk=pk)


# ==================== Agent Management Views ====================

@admin_required
def agent_list(request):
    """List all agents (admin only)"""
    agents = User.objects.select_related('profile', 'profile__role').all()
    return render(request, 'ticket/agent_list.html', {'agents': agents})


@admin_required
def agent_create(request):
    """Create a new agent (admin only)"""
    roles = Role.objects.all()
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role_id = request.POST.get('role')
        
        errors = {}
        if not username:
            errors['username'] = ['Username is required.']
        elif User.objects.filter(username=username).exists():
            errors['username'] = ['A user with this username already exists.']
        
        if not email:
            errors['email'] = ['Email is required.']
        elif User.objects.filter(email=email).exists():
            errors['email'] = ['A user with this email already exists.']
        
        if not errors:
            # Create user with default password
            user = User.objects.create_user(
                username=username,
                email=email,
                password='Pass@1234!',
                first_name=first_name,
                last_name=last_name,
            )
            
            # Create profile with role
            role = Role.objects.get(pk=role_id) if role_id else None
            UserProfile.objects.create(user=user, role=role)
            
            messages.success(request, f'Agent "{username}" created successfully with default password.')
            return redirect('agent_list')
        
        # Return form with errors
        return render(request, 'ticket/agent_create.html', {
            'roles': roles,
            'form': type('Form', (), {
                'username': type('Field', (), {'value': username, 'errors': errors.get('username', [])}),
                'email': type('Field', (), {'value': email, 'errors': errors.get('email', [])}),
                'first_name': type('Field', (), {'value': first_name}),
                'last_name': type('Field', (), {'value': last_name}),
                'role': type('Field', (), {'value': role_id}),
            })()
        })
    
    return render(request, 'ticket/agent_create.html', {'roles': roles, 'form': None})


@admin_required
def agent_edit(request, pk):
    """Edit an agent (admin only)"""
    agent = get_object_or_404(User, pk=pk)
    roles = Role.objects.all()
    
    # Ensure user has a profile
    if not hasattr(agent, 'profile'):
        UserProfile.objects.create(user=agent)
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role_id = request.POST.get('role')
        is_active = request.POST.get('is_active') == '1'
        reset_password = request.POST.get('reset_password') == '1'
        
        errors = {}
        if not email:
            errors['email'] = ['Email is required.']
        elif User.objects.filter(email=email).exclude(pk=pk).exists():
            errors['email'] = ['A user with this email already exists.']
        
        if not errors:
            agent.email = email
            agent.first_name = first_name
            agent.last_name = last_name
            agent.is_active = is_active
            
            if reset_password:
                agent.set_password('Pass@1234!')
                messages.info(request, 'Password has been reset to default.')
            
            agent.save()
            
            # Update role
            role = Role.objects.get(pk=role_id) if role_id else None
            agent.profile.role = role
            agent.profile.save()
            
            messages.success(request, f'Agent "{agent.username}" updated successfully.')
            return redirect('agent_list')
        
        return render(request, 'ticket/agent_edit.html', {
            'agent': agent,
            'roles': roles,
            'form': type('Form', (), {'email': type('Field', (), {'errors': errors.get('email', [])})})()
        })
    
    return render(request, 'ticket/agent_edit.html', {'agent': agent, 'roles': roles, 'form': None})


@admin_required
def agent_delete(request, pk):
    """Delete an agent (admin only)"""
    agent = get_object_or_404(User, pk=pk)
    
    # Prevent deleting yourself
    if agent.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('agent_list')
    
    if request.method == 'POST':
        username = agent.username
        agent.delete()
        messages.success(request, f'Agent "{username}" deleted successfully.')
        return redirect('agent_list')
    
    return render(request, 'ticket/agent_delete.html', {'agent': agent})