import json
import math
import time
import datetime as dt
import numpy as np


def calculate_engagement_rate(api_data):
    total_likes = sum([float(video['rate']) for video in api_data['videos']])
    total_views = sum([video['views'] for video in api_data['videos']])
    
    if total_views == 0:
        return 0
    return total_likes / (total_views + 0.01)


def smooth_stock_values_list(values, window_size=14): 
    smoothed_values = []
    
    for i in range(len(values)):
        start_index = max(0, i - window_size + 1)
        window = values[start_index:i + 1]
        weights = [math.exp(-0.1 * (len(window) - 1 - j)) for j in range(len(window))]
        weighted_sum = sum(w * v for w, v in zip(weights, window))
        smoothed_values.append(weighted_sum / sum(weights) if sum(weights) > 0 else window[-1])
    
    return smoothed_values


def calculate_trends_over_time(historical_data, window=7):  # Reduced window
    trends = {}
    dates = sorted(historical_data.keys())
    
    for i in range(len(dates)):
        start_index = max(0, i - window + 1)
        current_window = dates[start_index:i + 1]
        values = [historical_data[date] for date in current_window]
        trends[dates[i]] = sum(values) / len(values) if values else 0
    
    return trends


def calculate_follower_growth_rate(current_followers, previous_followers):
    if previous_followers > 0:
        return (current_followers - previous_followers) / previous_followers
    return 0

def calculate_historical_users():
    return {}


def calculate_frequency_of_posts(api_data):
    post_dates = [dt.datetime.strptime(video['added'], "%Y-%m-%d %H:%M:%S").date() for video in api_data['videos']]
    if not post_dates:
        return 0, 0, None, None  # Return None if no post dates are available
    
    first_post = min(post_dates)
    last_post = max(post_dates)
    days_span = (last_post - first_post).days + 1  # Include both the first and last day
    return len(api_data['videos']) / days_span if days_span > 0 else 0, days_span, first_post, last_post  # Return frequency, span, and dates

def normalize_data(data, field):
    max_value = max([model[field] for model in data])
    return [model[field] / max_value if max_value > 0 else 0 for model in data]

def calculate_stock_value(normalized_data, weights, index):
    stock_value = (
        normalized_data['likes'][index] * weights['likes'] +
        normalized_data['comments'][index] * weights['comments'] +
        normalized_data['followers'][index] * weights['followers'] +
        normalized_data['ratings'][index] * weights['ratings'] +
        normalized_data['frequency_of_posts'][index] * weights['frequency_of_posts']
    )
    return stock_value

def calculate_index(models_data, base_index_value=0):
    total_stock_value = sum([model['stock_value'] for model in models_data])
    return base_index_value + total_stock_value

def create_historical_stock_data(models_data, smoothing_window=7):
    history = {}
    
    for model in models_data:
        historical_values = {}
        historical_values[model['first_post'].isoformat()] = model['stock_value']
        
        posts = sorted(model['api_data']['videos'], key=lambda x: x['added'])
        previous_engagement = 0
        
        if posts:
            start_date = dt.datetime.strptime(posts[0]['added'], "%Y-%m-%d %H:%M:%S").date()
            end_date = dt.datetime.strptime(posts[-1]['added'], "%Y-%m-%d %H:%M:%S").date()
            date_range = [start_date + dt.timedelta(days=x) for x in range((end_date - start_date).days + 1)]
            
            last_value = model['stock_value']
            for date in date_range:
                date_str = date.isoformat()
                post = next((p for p in posts if dt.datetime.strptime(p['added'], "%Y-%m-%d %H:%M:%S").date() == date), None)
                
                if post:
                    current_engagement = (float(post['views']) + (float(post['rate']) / 5.0) * 100)
                    engagement_change = current_engagement - previous_engagement
                    last_value = max(0, last_value + engagement_change * 0.01)  # Scale change
                    previous_engagement = current_engagement
                historical_values[date_str] = last_value
            
            historical_values = smooth_stock_values(historical_values, smoothing_window)
            history[model['name']] = historical_values
    
    return history

def smooth_stock_values(historical_values, window_size=30):
    smoothed_values = {}
    dates = sorted(historical_values.keys())
    values = [historical_values[date] for date in dates]

    for i in range(len(values)):
        start_index = max(0, i - window_size + 1)  # Start index for the window
        window = values[start_index:i + 1]  # Get the values in the window
        smoothed_values[dates[i]] = sum(window) / len(window)  # Calculate the average of the window

    return smoothed_values


def calculate_returns(prices):
    # Calculate daily returns: (current_price - previous_price) / previous_price
    returns = []
    for i in range(1, len(prices)):
        daily_return = (prices[i] - prices[i - 1]) / prices[i - 1]
        returns.append(daily_return)
    return returns

def create_volatility_index(rolling_volatility):
    # Scale the rolling volatility to create the Volatility Index
    volatility_index = [v * 100 for v in rolling_volatility]
    return volatility_index






def calculate_engagement_growth(historical_data):
    growth = {}
    dates = sorted(historical_data.keys())
    for i in range(1, len(dates)):
        prev_val = historical_data[dates[i - 1]]
        curr_val = historical_data[dates[i]]
        growth[dates[i]] = (curr_val - prev_val) / prev_val if prev_val > 0 else 0
    return growth

def calculate_cumulative_returns(historical_data):
    values = list(historical_data.values())
    cumulative = [sum(values[:i+1]) for i in range(len(values))]
    return cumulative

def calculate_logarithmic_returns(historical_data):
    dates = sorted(historical_data.keys())
    log_returns = {}
    for i in range(1, len(dates)):
        prev_val = historical_data[dates[i - 1]]
        curr_val = historical_data[dates[i]]
        log_returns[dates[i]] = math.log(curr_val / prev_val) if prev_val > 0 else 0
    return log_returns

def calculate_volatility(values):
    if len(values) < 2:
        return 0
    mean_val = sum(values) / len(values)
    variance = sum((x - mean_val) ** 2 for x in values) / len(values)
    return round(math.sqrt(variance), 2)

def calculate_rolling_volatility(values, window):
    rolling_volatility = []
    for i in range(len(values) - window + 1):
        window_values = values[i:i + window]
        volatility = calculate_volatility(window_values)
        rolling_volatility.append(volatility)
    return rolling_volatility



# Keyword calculations

def calculate_keyword_engeagement():
    return
