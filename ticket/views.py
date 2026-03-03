from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Ticket, Comment, Attachment, ActivityLog
from .forms import TicketForm, CommentForm, AttachmentForm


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