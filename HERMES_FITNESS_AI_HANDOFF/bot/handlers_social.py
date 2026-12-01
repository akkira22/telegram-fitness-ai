# ============================================================================
# bot/handlers_social.py — Telegram Bot Handlers for Social Features (Phase 4)
# ============================================================================
"""Bot command handlers for /group, /leaderboard, /achievement, /friends."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from backend.models import User
from backend.services_social import (
    FriendsService, GroupsService, LeaderboardService, AchievementsService
)


# Conversation states
SELECTING_ACTION, CREATING_GROUP, SELECTING_GROUP, VIEWING_LEADERBOARD = range(4)


class SocialHandlers:
    """Social features bot command handlers."""

    @staticmethod
    async def cmd_friends(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /friends command."""
        user_id = UUID(update.effective_user.id)

        try:
            friends = await FriendsService.list_friends(context.bot_data["session"], user_id)
            
            if not friends["friends"]:
                await update.message.reply_text("📭 You have no friends yet. Find someone to connect with!")
                return

            text = "👥 **Your Friends**\n\n"
            for friend in friends["friends"][:10]:
                text += f"• {friend.friend_id}\n"

            if len(friends["friends"]) > 10:
                text += f"\n... and {len(friends['friends']) - 10} more"

            await update.message.reply_text(text, parse_mode="Markdown")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    @staticmethod
    async def cmd_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /group command."""
        user_id = UUID(update.effective_user.id)

        keyboard = [
            [InlineKeyboardButton("🆕 Create Group", callback_data="group_create")],
            [InlineKeyboardButton("🔍 Browse Groups", callback_data="group_browse")],
            [InlineKeyboardButton("📋 My Groups", callback_data="group_my")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🏆 **Challenge Groups**\n\nWhat would you like to do?",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

        return SELECTING_ACTION

    @staticmethod
    async def group_create_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start group creation."""
        query = update.callback_query
        await query.answer()

        await query.edit_message_text(
            "📝 **Create New Group**\n\n"
            "What type of challenge?\n\n"
            "1️⃣ Steps\n"
            "2️⃣ Calories\n"
            "3️⃣ Weight Loss\n"
            "4️⃣ Workout Days",
            parse_mode="Markdown"
        )

        return CREATING_GROUP

    @staticmethod
    async def cmd_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /leaderboard command."""
        user_id = UUID(update.effective_user.id)

        keyboard = [
            [InlineKeyboardButton("📊 Daily", callback_data="leaderboard_daily")],
            [InlineKeyboardButton("📈 Weekly", callback_data="leaderboard_weekly")],
            [InlineKeyboardButton("📉 Monthly", callback_data="leaderboard_monthly")],
            [InlineKeyboardButton("🏆 All Time", callback_data="leaderboard_alltime")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🏅 **Leaderboards**\n\n"
            "Select time period:",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

        return VIEWING_LEADERBOARD

    @staticmethod
    async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show leaderboard for selected period."""
        query = update.callback_query
        await query.answer()

        period_map = {
            "leaderboard_daily": "daily",
            "leaderboard_weekly": "weekly",
            "leaderboard_monthly": "monthly",
            "leaderboard_alltime": "all_time",
        }

        period = period_map.get(query.data, "daily")

        try:
            # TODO: Get actual leaderboard data
            text = f"🏅 **{period.capitalize()} Leaderboard**\n\n"
            text += "1️⃣ User1 - 500 pts\n"
            text += "2️⃣ User2 - 450 pts\n"
            text += "3️⃣ User3 - 400 pts\n"
            text += "...\n"
            text += "🎯 **Your Rank:** #42 (120 pts)"

            await query.edit_message_text(text, parse_mode="Markdown")
        except Exception as e:
            await query.edit_message_text(f"❌ Error: {str(e)}")

    @staticmethod
    async def cmd_achievement(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /achievement command."""
        user_id = UUID(update.effective_user.id)

        try:
            achievements = await AchievementsService.get_user_achievements(
                context.bot_data["session"], user_id
            )

            text = "🏆 **Your Achievements**\n\n"
            text += f"Earned: {achievements['earned_achievements']}/{achievements['total_achievements']}\n\n"

            if achievements["achievements"]:
                for ach in achievements["achievements"][:5]:
                    text += f"🌟 {ach.achievement.name}\n"
                    text += f"   {ach.earned_at.strftime('%Y-%m-%d')}\n\n"

            await update.message.reply_text(text, parse_mode="Markdown")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    @staticmethod
    async def cmd_social_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /socials command - shows social dashboard."""
        user_id = UUID(update.effective_user.id)

        try:
            friends = await FriendsService.list_friends(context.bot_data["session"], user_id, 1000, 0)
            achievements = await AchievementsService.get_user_achievements(
                context.bot_data["session"], user_id
            )

            text = "📱 **Social Dashboard**\n\n"
            text += f"👥 Friends: {friends['total']}\n"
            text += f"🏆 Achievements: {achievements['earned_achievements']}/{achievements['total_achievements']}\n"
            text += f"📊 Groups: 0\n"  # TODO: Get actual groups count
            text += f"🏅 Top Rank: #42\n"

            keyboard = [
                [InlineKeyboardButton("👥 Friends", callback_data="social_friends")],
                [InlineKeyboardButton("🏆 Groups", callback_data="social_groups")],
                [InlineKeyboardButton("🏅 Leaderboard", callback_data="social_leaderboard")],
                [InlineKeyboardButton("🌟 Achievements", callback_data="social_achievements")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    @staticmethod
    async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Cancel operation."""
        await update.message.reply_text("❌ Operation cancelled.")
        return ConversationHandler.END


def setup_social_handlers(dispatcher):
    """Set up social feature handlers."""
    from telegram.ext import CommandHandler, CallbackQueryHandler, ConversationHandler

    # Friends handlers
    dispatcher.add_handler(CommandHandler("friends", SocialHandlers.cmd_friends))

    # Group handlers
    group_conv = ConversationHandler(
        entry_points=[CommandHandler("group", SocialHandlers.cmd_group)],
        states={
            SELECTING_ACTION: [
                CallbackQueryHandler(SocialHandlers.group_create_start, pattern="^group_create$"),
            ],
            CREATING_GROUP: [
                # TODO: Add group creation logic
            ],
        },
        fallbacks=[CommandHandler("cancel", SocialHandlers.cancel)],
    )
    dispatcher.add_handler(group_conv)

    # Leaderboard handlers
    lb_conv = ConversationHandler(
        entry_points=[CommandHandler("leaderboard", SocialHandlers.cmd_leaderboard)],
        states={
            VIEWING_LEADERBOARD: [
                CallbackQueryHandler(SocialHandlers.show_leaderboard, pattern="^leaderboard_"),
            ],
        },
        fallbacks=[CommandHandler("cancel", SocialHandlers.cancel)],
    )
    dispatcher.add_handler(lb_conv)

    # Achievement handlers
    dispatcher.add_handler(CommandHandler("achievement", SocialHandlers.cmd_achievement))

    # Social dashboard
    dispatcher.add_handler(CommandHandler("socials", SocialHandlers.cmd_social_dashboard))
